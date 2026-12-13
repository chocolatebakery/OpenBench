"""Exercise the actual worker against a local Booot executable, without a server."""
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Client'))
import worker


@unittest.skipUnless(os.environ.get('BOOOT_TEST_ENGINE') and os.environ.get('BOOOT_TEST_NET'),
                     'set BOOOT_TEST_ENGINE and BOOOT_TEST_NET')
class BoootDatagenWorkerTest(unittest.TestCase):
    def test_worker_launches_engine_and_receives_exact_bullet_chunk(self):
        data = {
            'command': ('booot_datagen seed {SEED} base_seed 167284 count {COUNT} '
                        'out "{OUT}" threads {THREADS} network "{NETWORK}" book {BOOK} '
                        'nodes 100 soft_nodes 50 depth 2 opening_limit -1'),
            'seed': 167284,
            'chunk_count': 128,
        }
        cfg = SimpleNamespace(threads=2, workload={'test': {
            'id': 1, 'datagen': data, 'book': {'name': 'NONE', 'sha': None},
            'dev': {'sha': '0' * 40},
        }})
        heartbeat = SimpleNamespace(stop_requested=threading.Event())
        with tempfile.TemporaryDirectory(prefix='booot worker ') as tmp:
            output, log = str(Path(tmp) / 'chunk.bin'), str(Path(tmp) / 'worker.log')
            worker.run_datagen_command(cfg, os.environ['BOOOT_TEST_ENGINE'], output,
                                       log, heartbeat, os.environ['BOOOT_TEST_NET'])
            self.assertEqual(Path(output).stat().st_size, 128 * 32)
            self.assertIn('Positions: 128/128', Path(log).read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
