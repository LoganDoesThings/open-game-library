"""Compare matching unthrottled, headless core callbacks on Linux.

Build the Rust benchmark in release mode first. Supply the same core and game to
both hosts. The output is an experiment, not a gameplay performance measurement.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', required=True)
    parser.add_argument('--game', required=True)
    parser.add_argument('--frames', type=int, default=3600)
    parser.add_argument('--warmup', type=int, default=300)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--no-affinity', action='store_true')
    args = parser.parse_args()
    if args.frames < 1 or args.warmup < 0:
        parser.error('frames must be positive and warmup nonnegative')
    project = Path(__file__).resolve().parent.parent
    binary = project / 'benchmarks/rust_core_bench/target/release/savepoint-core-bench'
    if not binary.is_file():
        parser.error('Build the Rust benchmark in release mode first')
    if not Path(args.core).is_file() or not Path(args.game).is_file():
        parser.error('Core and game files must exist')
    env = os.environ.copy()
    env.update({'SDL_VIDEODRIVER': 'dummy', 'SDL_AUDIODRIVER': 'dummy', 'PYTHONPATH': str(project)})
    cpu = None
    if not args.no_affinity and hasattr(os, 'sched_getaffinity'):
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})
    results = []
    with tempfile.TemporaryDirectory(prefix='savepoint-benchmark-') as directory:
        for number, host in enumerate(('python', 'rust', 'rust', 'python', 'python', 'rust'), 1):
            root = Path(directory) / f'{number}-{host}'
            root.mkdir()
            executable = [sys.executable, str(project / 'benchmarks/python_core_bench.py')] if host == 'python' else [str(binary)]
            cmd = executable + ['--core', str(Path(args.core).absolute()), '--game', str(Path(args.game).absolute()), '--root', str(root), '--warmup', str(args.warmup), '--frames', str(args.frames)]
            process = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)
            if process.returncode:
                raise RuntimeError(f'{host} failed ({process.returncode}): {process.stderr[-2000:]}')
            result = next((line[7:] for line in process.stdout.splitlines() if line.startswith('RESULT ')), None)
            if not result:
                raise RuntimeError(f'{host} did not produce a result')
            data = json.loads(result)
            if host == 'rust':
                data['frame_sha256'] = hashlib.sha256((root / 'frame.raw').read_bytes()).hexdigest()
            results.append(data)
            print(f"{number}. {host}: {data['fps']:.2f} frames/s", flush=True)
    args.output.write_text(json.dumps({'cpu_affinity': cpu, 'warmup': args.warmup, 'trials': results}, indent=2) + '\n')
    print('Results:', args.output)


if __name__ == '__main__':
    main()
