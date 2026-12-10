import csv
import tempfile
import unittest
from pathlib import Path

import summarize


class TimingTests(unittest.TestCase):
    def test_medians_before_rounding(self):
        fields = ('size', 'strategy', 'repeat', 'seconds', 'worker_seconds',
                  'peak_RSS_bytes', 'nominal_candidates', 'admissible_candidates',
                  'solver_calls', 'K_endpoint', 'preprocessing_seconds', 'interval_seconds')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'timing.csv'
            with path.open('w', newline='') as handle:
                writer = csv.writer(handle)
                writer.writerow(fields)
                for method, seconds, calls in (
                    ('naive', [22, 22.5808325000, 23], 13),
                    ('endpoint_path', [5, 7.0019595004, 8], 7),
                ):
                    for repeat, second in enumerate(seconds):
                        writer.writerow((1, method, repeat, second, 1, 1048576,
                                         99, 65, calls, 7, 0.8, 0.5))
            report = summarize.timing(path, 'size', (1,), ('naive', 'endpoint_path'), 'seconds')
            self.assertEqual(report['1']['naive']['process_seconds_range'], [22.0, 23.0])
            self.assertEqual(report['1']['endpoint_path']['solver_calls'], 7)
            self.assertEqual(round(report['1']['endpoint_path']['speedup_over_naive'], 2), 3.22)
            with path.open('a') as handle:
                handle.write('1,naive,0,22,1,1048576,99,65,13,7,0.8,0.5\n')
            with self.assertRaisesRegex(ValueError, 'expected repeats'):
                summarize.timing(path, 'size', (1,), ('naive', 'endpoint_path'), 'seconds')

    def test_preservation_fails_loudly_when_winner_changes(self):
        core = dict(winner_equal=True, within_registered_tolerance=True,
                    minimum_score_differences={'GIS': 0, 'cost': 0}, atol=1e-7, rtol=1e-6)
        self.assertEqual(summarize.preservation([core]), {
            'comparisons_passed': 1, 'atol': 1e-7, 'rtol': 1e-6,
        })
        with self.assertRaisesRegex(ValueError, 'preservation'):
            summarize.preservation([dict(core, winner_equal=False)])


if __name__ == '__main__':
    unittest.main()
