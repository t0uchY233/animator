# /// script
# requires-python = ">=3.10,<3.15"
# dependencies = ["whiteboard-animator==0.1.1", "httpx>=0.27,<1"]
# ///
"""Entry point for the animator Agent Skill. Run from the user's workspace."""
from __future__ import annotations

import argparse
import logging
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent.parent


def doctor() -> int:
    from whiteboard_animator.craft_detector import CRAFT_MODEL_PATH

    def ffmpeg_lists(flag, name):
        if not shutil.which('ffmpeg'):
            return False
        result = subprocess.run(['ffmpeg', '-hide_banner', flag], capture_output=True, text=True, errors='replace', check=True)
        return any(line.split()[1:2] == [name] for line in result.stdout.splitlines())

    checks = {
        'FFmpeg': shutil.which('ffmpeg'), 'ffprobe': shutil.which('ffprobe'),
        'libx264': ffmpeg_lists('-encoders', 'libx264'),
        'CRAFT model': Path(CRAFT_MODEL_PATH).is_file(),
    }
    optional = {
        'AAC narration': ffmpeg_lists('-encoders', 'aac'),
        'subtitles / Reels (libass)': ffmpeg_lists('-filters', 'subtitles'),
        'Flite (English)': ffmpeg_lists('-filters', 'flite'),
        'eSpeak NG': shutil.which('espeak-ng'),
        'Fish credential present': bool(os.getenv('FISH_AUDIO_API_KEY', '').strip()),
    }
    print(f'Python {sys.version.split()[0]} | {shutil.disk_usage(Path.cwd()).free // 2**20} MiB free')
    for key, value in (checks | optional).items():
        print(f"[{'OK' if value else 'optional, missing' if key in optional else 'missing'}] {key}")
    if shutil.which('fc-match'):
        print('Subtitle font:', subprocess.check_output(['fc-match', 'DejaVu Sans'], text=True, errors='replace').strip())
    return 0 if all(checks.values()) else 1


def arguments():
    parser = argparse.ArgumentParser(prog='animator', description='Make whiteboard videos in a project folder.')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('doctor', help='check local tools without contacting any speech provider')
    demo = commands.add_parser('demo', help='render two illustrated scenes with reviewed Fish Audio narration')
    demo.add_argument('project', type=Path, help='new output folder')
    init = commands.add_parser('init', help='start a new project from the editable example')
    init.add_argument('project', type=Path)
    for name, help_text in [('prompts', 'prepare scene prompts for the agent’s image tool and extract narration'),
                            ('regions', 'locate drawings and labels on boards (grid/columns/rows or cluster guide) without replacing manual regions'),
                            ('clusters', 'export numbered ink-cluster overlays for custom creative boards')]:
        commands.add_parser(name, help=help_text).add_argument('project', type=Path)
    audio = commands.add_parser('audio', help='synthesize storyboard lines; reuse unchanged takes')
    audio.add_argument('project', type=Path)
    audio.add_argument('--provider', choices=['flite', 'espeak', 'fish'], required=True,
                       help='Fish for production; Flite/eSpeak for explicit offline previews')
    audio.add_argument('--voice', help='Flite voice, eSpeak language, or authorized Fish voice ID')
    audio.add_argument('--redo', nargs=2, type=int, metavar=('SCENE', 'BEAT'))
    for name in ['validate', 'approve', 'render', 'resume']:
        cmd = commands.add_parser(name)
        cmd.add_argument('project', type=Path)
        if name == 'approve':
            cmd.add_argument('--reviewer', required=True, help='who listened to the complete current WAVs')
        if name in ('render', 'resume'):
            cmd.add_argument('--silent', type=float, metavar='SECONDS', help='PNG files only; seconds per scene')
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument('--subtitles', action='store_const', dest='mode', const='subtitles')
            mode.add_argument('--reels', action='store_const', dest='mode', const='reels')
            cmd.set_defaults(mode='master')
            cmd.add_argument('--draft', action='store_true', help='12 fps instead of 24 fps')
    return parser.parse_args()


def run(args):
    from project import Shot, Storyboard, prepare, review_hash
    from video import export
    from speech import synthesize

    if args.command == 'doctor':
        return doctor()
    root = args.project.resolve()
    sample = HERE / 'assets' / 'bottleneck'
    if args.command == 'init':
        shutil.copytree(sample, root, ignore=shutil.ignore_patterns('*.wav', 'approval.sha256', 'audio_timings.json'))
        print(f'Editable example at {root}. Voice, timings and approval deliberately excluded.')
        return 0
    if args.command == 'demo':
        shutil.copytree(sample, root)
        args.mode = 'master'
        args.draft = False
    if not root.is_dir():
        raise ValueError(f'no project directory: {root}')
    if getattr(args, 'silent', None) is not None:
        if args.mode != 'master' or not math.isfinite(args.silent) or args.silent < 0.1:
            raise ValueError('silent output requires at least 0.1 seconds and no captions')
        images = sorted(root.glob('scene_*.png'))
        files = [root / f'scene_{i:02d}.png' for i in range(len(images))]
        if not images or set(images) != set(files):
            raise ValueError('supply consecutive scene_00.png, scene_01.png, ...')
        shots = [Shot(path, None, [], [], args.silent) for path in files]
    else:
        board = Storyboard.model_validate_json((root / 'storyboard.json').read_bytes())
        if args.command in ('prompts', 'regions', 'clusters'):
            import boards
            if args.command == 'prompts':
                boards.prompts(root, board)
            elif args.command == 'regions':
                boards.regions(root, board)
            else:
                for i in range(len(board.scenes)):
                    image = root / f'scene_{i:02}.png'
                    png_out, json_out = boards.write_cluster_guide(image)
                    print(f'{png_out} + {json_out}')
            return 0
        if args.command == 'audio':
            synthesize(root, board.lines, args.provider, args.voice, tuple(args.redo) if args.redo else None)
            print('Listen to all scene WAVs and compare them with the script before approval.')
            return 0
        shots = prepare(root, board)
        approval = root / 'approval.sha256'
        fingerprint = review_hash(shots)
        if args.command == 'validate':
            print('Inputs valid. Validation does not certify pronunciation.')
            return 0
        if args.command == 'approve':
            if not args.reviewer.strip() or '\n' in args.reviewer:
                raise ValueError('identify the listener on one line')
            with (root / 'audio_qc_report.md').open('a', encoding='utf-8') as report:
                report.write(f'\nReviewed by {args.reviewer}: {len(shots)} scenes, audio and transcript {fingerprint}.\n')
            approval.write_text(fingerprint, encoding='ascii')
            return 0
        if not approval.is_file() or approval.read_text('ascii') != fingerprint:
            raise ValueError('audio not approved or changed. Listen to the current WAVs, then use approve --reviewer NAME')
    export(root, shots, args.mode, 12 if args.draft else 24, args.command == 'resume')
    return 0


if __name__ == '__main__':
    for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
        os.environ[variable] = '1'
    if hasattr(os, 'sched_setaffinity'):
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)
    try:
        sys.exit(run(arguments()))
    except subprocess.CalledProcessError as error:
        detail = error.stderr or ''
        if isinstance(detail, bytes):
            detail = detail.decode(errors='replace')
        sys.exit(f'{error.cmd[0]} failed: {detail.strip() or error.returncode}')
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f'animator: {error}')
