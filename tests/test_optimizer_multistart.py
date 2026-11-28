from copy import deepcopy
from datetime import datetime
import unittest

from optimizer.optimization import place_trays, _pack_ordered
from optimizer.adapter import run_optimizer
from validation.validator import validate_placement


def part(index, weight, hour=8):
    return dict(order_id=str(index), part_name=str(index), length=80,
                width=60, height=40, weight=weight,
                order_time=datetime(2025, 9, 16, hour))


class OptimizerTests(unittest.TestCase):
    def test_multiple_orders_improve_tray_count_without_mutation(self):
        details = [part(i, w) for i, w in enumerate([80, 100, 40, 120, 60])]
        original = deepcopy(details)
        self.assertEqual(len(_pack_ordered(details)), 3)
        self.assertEqual(len(place_trays(details)), 2)
        self.assertEqual(details, original)

    def test_shifts_restart_numbering_and_do_not_mix(self):
        trays = place_trays([part(1, 20), part(2, 20, 12)])
        self.assertEqual([t['number'] for t in trays], [1, 1])
        self.assertTrue(all(len(t['placements']) == 1 for t in trays))

    def test_adapter_reports_impossible_parts_and_validates_placements(self):
        details = [part(1, 150), part(2, 60), part(3, 40), part(4, 201)]
        result, parts = run_optimizer({'2025-09-16_AM': details})
        self.assertEqual([p.id for p in result.unplaced_parts], ['4'])
        valid, valid_parts = run_optimizer({'2025-09-16_AM': details[:3]})
        self.assertTrue(validate_placement(valid, original_parts=valid_parts).is_valid)

    def test_nonfinite_and_nonpositive_data_rejected(self):
        for value in (0, -1, float('nan'), float('inf')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                place_trays([{**part(1, 10), 'height': value}])

    def test_empty(self):
        self.assertEqual(place_trays([]), [])
