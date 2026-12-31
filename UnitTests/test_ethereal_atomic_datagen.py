"""Exercise the actual worker against a local Ethereal executable, without a server."""
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'Client'))
import worker
import OpenBench.config


class EtherealConfigTest(unittest.TestCase):
    def test_engine_is_valid_and_routed_to_atomic(self):
        config = OpenBench.config.create_openbench_config()
        self.assertIn('Ethereal-Atomic', config['engines'])
        self.assertEqual(worker.ENGINE_VARIANTS['ETHEREAL-ATOMIC'], ('cutechess', 'atomic'))
        self.assertEqual(worker.CLIENT_VERSION, config['client_version'])


@unittest.skipUnless(os.environ.get('ETHEREAL_TEST_ENGINE') and os.environ.get('ETHEREAL_TEST_NET'),
                     'set ETHEREAL_TEST_ENGINE and ETHEREAL_TEST_NET')
class EtherealDatagenWorkerTest(unittest.TestCase):
    def run_preset(self, name, replace=()):
        presets = OpenBench.config.load_engine_config('Ethereal-Atomic')['datagen_presets']
        command = presets[name]['datagen_command']
        for old, new in replace:
            self.assertIn(old, command)
            command = command.replace(old, new)
        data = {'command': command, 'seed': 167284, 'chunk_count': 128}
        cfg = SimpleNamespace(threads=2, workload={'test': {
            'id': 1, 'datagen': data, 'book': {'name': 'NONE', 'sha': None},
            'dev': {'sha': '0' * 40},
        }})
        heartbeat = SimpleNamespace(stop_requested=threading.Event())
        with tempfile.TemporaryDirectory(prefix='ethereal worker ') as tmp:
            output, log = str(Path(tmp) / 'chunk.bin'), str(Path(tmp) / 'worker.log')
            worker.run_datagen_command(cfg, os.environ['ETHEREAL_TEST_ENGINE'], output,
                                       log, heartbeat, os.environ['ETHEREAL_TEST_NET'])
            self.assertEqual(Path(output).stat().st_size, 128 * 32)

    def test_selfplay_preset(self):
        self.run_preset('default')

    @unittest.skipUnless(os.environ.get('ETHEREAL_TEST_OPPONENT'), 'set ETHEREAL_TEST_OPPONENT')
    def test_adversarial_preset(self):
        self.run_preset('Adversarial', [('Opponents/opponent', os.environ['ETHEREAL_TEST_OPPONENT'])])


if __name__ == '__main__':
    unittest.main()
