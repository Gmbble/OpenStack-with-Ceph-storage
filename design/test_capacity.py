"""
Tests for capacity.py. They use only the standard library, so CI needs no install.

Run:  python3 -m unittest discover -s design -p 'test_*.py' -v

Most expected numbers come from docs/10-sizing.md (500 TB, 25% a year, 3 years,
3 copies, 70% fill -> about 977 / 2,930 / 4,185 TB), so a failing test means the
calculator no longer agrees with the documentation.
"""

import contextlib
import io
import unittest

import capacity


class GrowthAndStorage(unittest.TestCase):
    def test_document_example_storage(self):
        # 500 TB today -> about 977 TB -> x3 copies -> /0.70 fill
        r = capacity.size(vms=1, vcpu_per_vm=1, ram_gb_per_vm=1, usable_tb=500)
        self.assertAlmostEqual(r["usable_end_tb"], 976.6, places=1)
        self.assertAlmostEqual(r["stored_tb"], 2929.7, places=1)
        self.assertAlmostEqual(r["raw_tb"], 4185.3, places=1)

    def test_nodes_round_up(self):
        # 4185.3 TB raw / 192 TB per node = 21.8 -> 22 nodes
        r = capacity.size(vms=1, vcpu_per_vm=1, ram_gb_per_vm=1, usable_tb=500)
        self.assertEqual(r["nodes_by_capacity"], 22)
        self.assertEqual(r["storage_nodes"], 22)

    def test_minimum_storage_nodes(self):
        # A tiny cluster still gets 4 nodes so Ceph has room to rebuild.
        r = capacity.size(vms=1, vcpu_per_vm=1, ram_gb_per_vm=1, usable_tb=1)
        self.assertEqual(r["storage_nodes"], 4)


class RebuildCheck(unittest.TestCase):
    def test_four_nodes_at_70_percent_is_too_full(self):
        # 4 nodes x 100 TB at 70% fill = 280 TB stored. Lose one node -> 280/300.
        self.assertAlmostEqual(capacity.fill_after_node_loss(280, 4, 100), 0.9333, places=3)

    def test_nodes_are_added_when_check_fails(self):
        # copies=1 and usable=280 gives exactly 4 nodes by capacity (400 TB raw),
        # but 93% after a node loss is above 85%, so the calculator adds a node.
        r = capacity.size(vms=1, vcpu_per_vm=1, ram_gb_per_vm=1, usable_tb=280,
                          years=0, copies=1, node_raw_tb=100)
        self.assertEqual(r["nodes_by_capacity"], 4)
        self.assertEqual(r["storage_nodes"], 5)
        self.assertLess(r["fill_after_loss"], capacity.NEARFULL)

    def test_six_nodes_is_the_smallest_that_holds_at_70_percent(self):
        # Rule of thumb from the roadmap: at 70% fill, 5 nodes give 87.5%, 6 give 84%.
        self.assertGreaterEqual(70 * 5 / 4, 85)
        self.assertLess(70 * 6 / 5, 85)


class Compute(unittest.TestCase):
    def test_example_1000_vms(self):
        # 1000 VMs x 8 vCPU x 32 GB, 3 years: RAM is the limit (1:1), not CPU (4:1).
        r = capacity.size(vms=1000, vcpu_per_vm=8, ram_gb_per_vm=32, usable_tb=500)
        self.assertEqual(r["nodes_by_cpu"], 31)
        self.assertEqual(r["nodes_by_ram"], 62)
        self.assertEqual(r["limit"], "RAM")
        self.assertEqual(r["compute_nodes"], 64)  # 62 + 2 spare

    def test_more_overcommit_needs_fewer_cpu_nodes(self):
        a = capacity.size(vms=1000, vcpu_per_vm=8, ram_gb_per_vm=1, usable_tb=1,
                          cpu_overcommit=4)
        b = capacity.size(vms=1000, vcpu_per_vm=8, ram_gb_per_vm=1, usable_tb=1,
                          cpu_overcommit=8)
        self.assertLess(b["nodes_by_cpu"], a["nodes_by_cpu"])


class Inputs(unittest.TestCase):
    def test_bad_values_are_rejected(self):
        with self.assertRaises(ValueError):
            capacity.size(vms=0, vcpu_per_vm=1, ram_gb_per_vm=1, usable_tb=1)
        with self.assertRaises(ValueError):
            capacity.size(vms=1, vcpu_per_vm=1, ram_gb_per_vm=1, usable_tb=1,
                          target_fill=1.2)

    def test_cli_prints_a_report(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = capacity.main(["--vms", "1000", "--vcpu-per-vm", "8",
                                  "--ram-gb-per-vm", "32", "--usable-tb", "500",
                                  "--years", "3"])
        self.assertEqual(code, 0)
        self.assertIn("TOTAL compute nodes: 64", out.getvalue())
        self.assertIn("TOTAL storage nodes after rebuild check: 22", out.getvalue())


if __name__ == "__main__":
    unittest.main()
