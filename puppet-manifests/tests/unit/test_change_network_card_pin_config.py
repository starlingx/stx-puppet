#
# Copyright (c) 2026 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#
"""Tests for change_network_card_pin_config.

The fixtures in data/ are the DPLL pins returned by pynetlink
NetlinkDPLL().get_all_pins() on GNR-D systems:

  dell_xr8720t_bios_1.1.1.json          Dell XR8720t, BIOS 1.1.1
  dell_xr8720t_bios_1.3.15.json         Dell XR8720t, BIOS 1.3.15
  dell_xr8720t_bios_1.3.15_two_ice.json Dell XR8720t, BIOS 1.3.15, two ice
                                        DPLL devices (older kernel)
  hpe_el140_gen12_bios_1.30.json        HPE ProLiant EL140 Gen12, BIOS 1.30

The zl3073x inputs are wired the same way on these boards, but the board
firmware gives them different pin types and board labels.
"""

import enum
import importlib.util
import io
import json
import os
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr
from contextlib import redirect_stdout
from unittest import mock

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(_TESTS_DIR, 'data')
_PUPPET_MANIFESTS_DIR = os.path.abspath(os.path.join(_TESTS_DIR, '..', '..'))
SCRIPT_PATH = os.path.join(
    _PUPPET_MANIFESTS_DIR,
    'debian', 'trixie', 'src', 'modules', 'platform', 'files',
    'change_network_card_pin_config.py')

_SCRIPT_EXISTS = os.path.isfile(SCRIPT_PATH)

DELL_1_1_1 = 'dell_xr8720t_bios_1.1.1.json'
DELL_1_3_15 = 'dell_xr8720t_bios_1.3.15.json'
DELL_1_3_15_TWO_ICE = 'dell_xr8720t_bios_1.3.15_two_ice.json'
HPE_1_30 = 'hpe_el140_gen12_bios_1.30.json'
ALL_BOARDS = (DELL_1_1_1, DELL_1_3_15, DELL_1_3_15_TWO_ICE, HPE_1_30)
DELL_BOARDS = (DELL_1_1_1, DELL_1_3_15, DELL_1_3_15_TWO_ICE)

GROUPS = ('gnss', 'synce', 'ptp', 'ext')

# Expected pin IDs per group and board. Same chip inputs on every board,
# except the 'ext' inputs that carry a board label.
EXPECTED = {
    DELL_1_1_1: {'gnss': [4, 7], 'synce': [2, 3], 'ptp': [0, 1],
                 'ext': [5]},
    DELL_1_3_15: {'gnss': [4, 7], 'synce': [2, 3], 'ptp': [0, 1],
                  'ext': [6]},
    DELL_1_3_15_TWO_ICE: {'gnss': [4, 7], 'synce': [2, 3], 'ptp': [0, 1],
                          'ext': [6]},
    HPE_1_30: {'gnss': [4, 7], 'synce': [2, 3], 'ptp': [0, 1],
               'ext': [5, 6]},
}

EXPECTED_BOARD_LABELS = {
    DELL_1_1_1: {
        'gnss': ['GNSS_10M_IN', 'GNSS_1PPS_IN'],
        'synce': ['CLK_78M125_NAC0_SYNCE0', 'CLK_78M125_NAC0_SYNCE1'],
        'ptp': ['ETH01_SDP_TIMESYNC_0', 'ETH01_SDP_TIMESYNC_2'],
        'ext': ['1EPPS_IN'],
    },
    DELL_1_3_15: {
        'gnss': ['GNSS_10M_IN', 'GNSS_1PPS_IN'],
        'synce': ['CLK_78M125_NAC0_SYNCE0', 'CLK_78M125_NAC0_SYNCE1'],
        'ptp': ['ETH01_SDP_TIMESYNC_0', 'ETH01_SDP_TIMESYNC_2'],
        'ext': ['1EPPS_IN'],
    },
    HPE_1_30: {
        'gnss': ['GNSS_10M_IN', 'GNSS_1PPS_IN'],
        'synce': ['RCLKA_IN', 'RCLKB_IN'],
        'ptp': ['1PPS_IN0', '1PPS_IN1'],
        'ext': ['SMA1_IN', 'SMA3_IN'],
    },
}


class PinType(enum.Enum):
    MUX = 'mux'
    EXT = 'ext'
    SYNCE = 'synce-eth-port'
    INT_OSCILLATOR = 'int-oscillator'
    GNSS = 'gnss'


class PinDirection(enum.Enum):
    INPUT = 'input'
    OUTPUT = 'output'


class FakePin:  # pylint: disable=too-few-public-methods,too-many-instance-attributes
    def __init__(self, record):
        self.pin_id = record['pin_id']
        self.dev_id = record['dev_id']
        self.dev_module_name = record['dev_module_name']
        self.pin_package_label = record['pin_package_label']
        self.pin_board_label = record['pin_board_label']
        self.pin_type = PinType(record['pin_type'])
        self.pin_direction = PinDirection(record['pin_direction'])


def load_fixture(name):
    with open(os.path.join(_DATA_DIR, name), encoding='utf-8') as f:
        return json.load(f)


def board_pins(name):
    return [FakePin(r) for r in load_fixture(name)['pins']]


class FakeNetlinkDPLL:
    """Records set calls; can fail for chosen pin IDs."""

    pins = []
    fail_ids = set()
    last = None

    def __init__(self):
        self.priority_calls = []
        self.state_calls = []
        FakeNetlinkDPLL.last = self

    @staticmethod
    def get_all_pins():
        return list(FakeNetlinkDPLL.pins)

    def set_pin_priority(self, pin_id, priority):
        if pin_id in FakeNetlinkDPLL.fail_ids:
            raise RuntimeError('netlink error')
        self.priority_calls.append((pin_id, priority))

    def set_pin_state(self, pin_id, state):
        if pin_id in FakeNetlinkDPLL.fail_ids:
            raise RuntimeError('netlink error')
        self.state_calls.append((pin_id, state))


def _load_module():
    """Load the script as a module with pynetlink stubbed."""
    fake_pynetlink = types.ModuleType('pynetlink')
    fake_pynetlink.NetlinkDPLL = FakeNetlinkDPLL
    fake_dpll = types.ModuleType('pynetlink.dpll')
    fake_constants = types.ModuleType('pynetlink.dpll.constants')
    fake_constants.PinType = PinType
    fake_constants.PinDirection = PinDirection
    modules = {
        'pynetlink': fake_pynetlink,
        'pynetlink.dpll': fake_dpll,
        'pynetlink.dpll.constants': fake_constants,
    }
    with mock.patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location(
            'change_network_card_pin_config', SCRIPT_PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return mod


class _Base(unittest.TestCase):

    def setUp(self):
        self.mod = _load_module()
        FakeNetlinkDPLL.pins = []
        FakeNetlinkDPLL.fail_ids = set()
        FakeNetlinkDPLL.last = None

    def matched(self, pins, group):
        return sorted({p.pin_id for p in pins
                       if p.dev_module_name == 'zl3073x' and
                       self.mod.pin_in_group(p, group)})

    def apply(self, pins, config):
        FakeNetlinkDPLL.pins = pins
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = self.mod.apply_config(config)
        return rc, FakeNetlinkDPLL.last, out.getvalue(), err.getvalue()


@unittest.skipUnless(_SCRIPT_EXISTS, "Script not present in this distro")
class TestFixtures(_Base):
    """The fixtures have the shape the tests rely on."""

    def test_zl3073x_inputs_on_every_board(self):
        packages = {'REF0P', 'REF0N', 'REF1P', 'REF1N', 'REF2N',
                    'REF3P', 'REF3N', 'REF4P', 'REF4N'}
        for board in ALL_BOARDS:
            with self.subTest(board=board):
                pins = board_pins(board)
                for dev_id in (0, 1):
                    found = {p.pin_package_label for p in pins
                             if p.dev_module_name == 'zl3073x' and
                             p.dev_id == dev_id and
                             p.pin_direction == PinDirection.INPUT}
                    self.assertEqual(found, packages)

    def test_inputs_listed_once_per_dpll_device(self):
        for board in ALL_BOARDS:
            with self.subTest(board=board):
                inputs = [p for p in board_pins(board)
                          if p.dev_module_name == 'zl3073x' and
                          p.pin_direction == PinDirection.INPUT]
                self.assertEqual(len(inputs), 18)

    def test_firmware_differences_are_captured(self):
        """Pin type and board label differ between the fixtures."""
        def by_package(board):
            return {p.pin_package_label: p for p in board_pins(board)
                    if p.dev_module_name == 'zl3073x' and p.dev_id == 0 and
                    p.pin_direction == PinDirection.INPUT}
        dell_old = by_package(DELL_1_1_1)
        dell_new = by_package(DELL_1_3_15)
        hpe = by_package(HPE_1_30)
        self.assertEqual(dell_old['REF1P'].pin_type, PinType.SYNCE)
        self.assertEqual(dell_new['REF1P'].pin_type, PinType.MUX)
        self.assertEqual(dell_new['REF0N'].pin_type, PinType.EXT)
        self.assertEqual(hpe['REF0N'].pin_type, PinType.GNSS)
        self.assertEqual(dell_old['REF3P'].pin_board_label, '1EPPS_IN')
        self.assertIsNone(dell_old['REF3N'].pin_board_label)
        self.assertIsNone(dell_new['REF3P'].pin_board_label)
        self.assertEqual(dell_new['REF3N'].pin_board_label, '1EPPS_IN')

    def test_two_ice_fixture_has_extra_ice_device(self):
        modules = [d['dev_module_name']
                   for d in load_fixture(DELL_1_3_15_TWO_ICE)['devices']]
        self.assertEqual(modules.count('ice'), 2)


@unittest.skipUnless(_SCRIPT_EXISTS, "Script not present in this distro")
class TestGroupMembership(_Base):

    def test_expected_pins_per_board(self):
        for board in ALL_BOARDS:
            pins = board_pins(board)
            for group in GROUPS:
                with self.subTest(board=board, group=group):
                    self.assertEqual(self.matched(pins, group),
                                     EXPECTED[board][group])

    def test_expected_board_labels(self):
        for board, groups in EXPECTED_BOARD_LABELS.items():
            pins = board_pins(board)
            for group, labels in groups.items():
                with self.subTest(board=board, group=group):
                    found = sorted({p.pin_board_label for p in pins
                                    if p.dev_module_name == 'zl3073x' and
                                    self.mod.pin_in_group(p, group)})
                    self.assertEqual(found, labels)

    def test_same_chip_inputs_on_every_board(self):
        """gnss, synce and ptp select the same chip inputs on all boards."""
        for group in ('gnss', 'synce', 'ptp'):
            results = {board: self.matched(board_pins(board), group)
                       for board in ALL_BOARDS}
            with self.subTest(group=group):
                self.assertEqual(len(set(map(tuple, results.values()))), 1,
                                 results)

    def test_groups_are_disjoint(self):
        for board in ALL_BOARDS:
            pins = board_pins(board)
            with self.subTest(board=board):
                seen = []
                for group in GROUPS:
                    seen.extend(self.matched(pins, group))
                self.assertEqual(len(seen), len(set(seen)))

    def test_outputs_never_match(self):
        for board in ALL_BOARDS:
            outputs = [p for p in board_pins(board)
                       if p.pin_direction == PinDirection.OUTPUT]
            self.assertTrue(outputs)
            for group in GROUPS:
                with self.subTest(board=board, group=group):
                    self.assertFalse(any(self.mod.pin_in_group(p, group)
                                         for p in outputs))

    def test_unlabeled_inputs_never_match(self):
        for board in ALL_BOARDS:
            unlabeled = [p for p in board_pins(board)
                         if p.pin_direction == PinDirection.INPUT and
                         not p.pin_board_label]
            for group in GROUPS:
                with self.subTest(board=board, group=group):
                    self.assertFalse(any(self.mod.pin_in_group(p, group)
                                         for p in unlabeled))

    def test_dell_unlabeled_inputs_exist(self):
        """Dell has unlabeled inputs, so the label rule is exercised."""
        for board in DELL_BOARDS:
            unlabeled = sorted({p.pin_package_label
                                for p in board_pins(board)
                                if p.dev_module_name == 'zl3073x' and
                                p.pin_direction == PinDirection.INPUT and
                                not p.pin_board_label})
            with self.subTest(board=board):
                self.assertEqual(len(unlabeled), 2)
                self.assertIn('REF4N', unlabeled)

    def test_membership_ignores_pin_type(self):
        """Any firmware pin type gives the same groups."""
        for board in ALL_BOARDS:
            for pin_type in PinType:
                pins = board_pins(board)
                for p in pins:
                    p.pin_type = pin_type
                for group in GROUPS:
                    with self.subTest(board=board, type=pin_type.value,
                                      group=group):
                        self.assertEqual(self.matched(pins, group),
                                         EXPECTED[board][group])

    def test_membership_ignores_board_label_text(self):
        """Renaming a labelled input does not change its group."""
        for board in ALL_BOARDS:
            pins = board_pins(board)
            for p in pins:
                if p.pin_board_label:
                    p.pin_board_label = 'RENAMED'
            for group in GROUPS:
                with self.subTest(board=board, group=group):
                    self.assertEqual(self.matched(pins, group),
                                     EXPECTED[board][group])

    def test_hpe_sdp_inputs_are_ptp_not_gnss(self):
        """HPE types the NIC SDP inputs 'gnss'; they still belong to ptp."""
        pins = board_pins(HPE_1_30)
        sdp = [p for p in pins if p.pin_package_label in ('REF0P', 'REF0N')]
        self.assertTrue(all(p.pin_type == PinType.GNSS for p in sdp))
        for p in sdp:
            self.assertTrue(self.mod.pin_in_group(p, 'ptp'))
            self.assertFalse(self.mod.pin_in_group(p, 'gnss'))

    def test_dell_mux_synce_inputs_are_synce(self):
        pins = board_pins(DELL_1_3_15)
        synce = [p for p in pins if p.dev_module_name == 'zl3073x' and
                 p.pin_package_label in ('REF1P', 'REF1N')]
        self.assertTrue(all(p.pin_type == PinType.MUX for p in synce))
        self.assertTrue(all(self.mod.pin_in_group(p, 'synce')
                            for p in synce))

    def test_group_table_is_complete(self):
        self.assertEqual(sorted(self.mod.PIN_GROUPS), sorted(GROUPS))


@unittest.skipUnless(_SCRIPT_EXISTS, "Script not present in this distro")
class TestApplyConfig(_Base):

    def test_priority_per_group_per_board(self):
        for board in ALL_BOARDS:
            for group in GROUPS:
                with self.subTest(board=board, group=group):
                    rc, dpll, _, _ = self.apply(
                        board_pins(board), [{'group': group, 'priority': 5}])
                    self.assertEqual(rc, 0)
                    self.assertEqual(
                        sorted(dpll.priority_calls),
                        [(i, 5) for i in EXPECTED[board][group]])
                    self.assertEqual(dpll.state_calls, [])

    def test_state_per_group_per_board(self):
        for board in ALL_BOARDS:
            for group in GROUPS:
                with self.subTest(board=board, group=group):
                    rc, dpll, _, _ = self.apply(
                        board_pins(board),
                        [{'group': group, 'state': 'selectable'}])
                    self.assertEqual(rc, 0)
                    self.assertEqual(
                        sorted(dpll.state_calls),
                        [(i, 'selectable') for i in EXPECTED[board][group]])
                    self.assertEqual(dpll.priority_calls, [])

    def test_each_pin_set_once_across_dpll_devices(self):
        """Pins are listed per DPLL device but must be set only once."""
        for board in ALL_BOARDS:
            with self.subTest(board=board):
                _, dpll, _, _ = self.apply(
                    board_pins(board), [{'group': 'synce', 'priority': 5}])
                ids = [i for i, _ in dpll.priority_calls]
                self.assertEqual(len(ids), len(set(ids)))

    def test_full_config_on_every_board(self):
        config = [
            {'group': 'gnss', 'priority': 0},
            {'group': 'synce', 'priority': 5},
            {'group': 'ptp', 'priority': 9},
            {'group': 'ext', 'priority': 13},
            {'group': 'synce', 'state': 'selectable'},
            {'group': 'ext', 'state': 'disconnected'},
        ]
        for board in ALL_BOARDS:
            exp = EXPECTED[board]
            with self.subTest(board=board):
                rc, dpll, out, _ = self.apply(board_pins(board), config)
                self.assertEqual(rc, 0)
                self.assertEqual(
                    sorted(dpll.priority_calls),
                    sorted([(i, 0) for i in exp['gnss']] +
                           [(i, 5) for i in exp['synce']] +
                           [(i, 9) for i in exp['ptp']] +
                           [(i, 13) for i in exp['ext']]))
                self.assertEqual(
                    sorted(dpll.state_calls),
                    sorted([(i, 'selectable') for i in exp['synce']] +
                           [(i, 'disconnected') for i in exp['ext']]))
                self.assertNotIn('WARNING', out)

    def test_priority_and_state_in_one_entry(self):
        rc, dpll, _, _ = self.apply(
            board_pins(HPE_1_30),
            [{'group': 'ptp', 'priority': 6, 'state': 'selectable'}])
        self.assertEqual(rc, 0)
        self.assertEqual(sorted(dpll.priority_calls), [(0, 6), (1, 6)])
        self.assertEqual(sorted(dpll.state_calls),
                         [(0, 'selectable'), (1, 'selectable')])

    def test_priority_given_as_string(self):
        rc, dpll, _, _ = self.apply(board_pins(DELL_1_3_15),
                                    [{'group': 'synce', 'priority': '7'}])
        self.assertEqual(rc, 0)
        self.assertEqual(sorted(dpll.priority_calls), [(2, 7), (3, 7)])

    def test_unlabeled_inputs_never_set(self):
        config = [{'group': g, 'priority': 1} for g in GROUPS]
        for board in DELL_BOARDS:
            pins = board_pins(board)
            unlabeled = {p.pin_id for p in pins
                         if p.dev_module_name == 'zl3073x' and
                         p.pin_direction == PinDirection.INPUT and
                         not p.pin_board_label}
            with self.subTest(board=board):
                _, dpll, _, _ = self.apply(pins, config)
                self.assertFalse(unlabeled &
                                 {i for i, _ in dpll.priority_calls})

    def test_ice_pins_never_set(self):
        config = [{'group': g, 'priority': 1} for g in GROUPS]
        for board in ALL_BOARDS:
            pins = board_pins(board)
            ice = {p.pin_id for p in pins if p.dev_module_name == 'ice'}
            self.assertTrue(ice)
            with self.subTest(board=board):
                _, dpll, _, _ = self.apply(pins, config)
                self.assertFalse(ice & {i for i, _ in dpll.priority_calls})

    def test_non_gnrd_board_skips(self):
        """Only ice pins (no zl3073x): nothing to do, rc 0."""
        pins = [p for p in board_pins(DELL_1_3_15_TWO_ICE)
                if p.dev_module_name == 'ice']
        rc, dpll, out, _ = self.apply(pins, [{'group': 'synce',
                                              'priority': 5}])
        self.assertEqual(rc, 0)
        self.assertEqual(dpll.priority_calls, [])
        self.assertIn('not GNR-D hardware', out)

    def test_no_match_warns_and_lists_inputs(self):
        """A board with no pin for a group gets a warning, rc 0."""
        pins = [p for p in board_pins(DELL_1_3_15)
                if p.pin_package_label not in ('REF0P', 'REF0N')]
        rc, dpll, out, _ = self.apply(pins, [{'group': 'ptp',
                                              'priority': 6}])
        self.assertEqual(rc, 0)
        self.assertEqual(dpll.priority_calls, [])
        self.assertIn('WARNING: no matching pins for group=ptp', out)
        self.assertIn('REF1P:CLK_78M125_NAC0_SYNCE0:mux', out)
        self.assertNotIn('OUT', out.split('inputs:')[1])

    def test_no_match_does_not_stop_other_groups(self):
        pins = [p for p in board_pins(HPE_1_30)
                if p.pin_package_label not in ('REF1P', 'REF1N')]
        rc, dpll, out, _ = self.apply(pins, [
            {'group': 'synce', 'priority': 5},
            {'group': 'ptp', 'priority': 6}])
        self.assertEqual(rc, 0)
        self.assertIn('group=synce', out)
        self.assertEqual(sorted(dpll.priority_calls), [(0, 6), (1, 6)])

    def test_netlink_error_returns_1_and_continues(self):
        FakeNetlinkDPLL.fail_ids = {2}
        rc, dpll, _, err = self.apply(board_pins(DELL_1_3_15), [
            {'group': 'synce', 'priority': 5},
            {'group': 'ptp', 'priority': 6}])
        self.assertEqual(rc, 1)
        self.assertIn('Failed to set pin 2', err)
        self.assertEqual(sorted(dpll.priority_calls),
                         [(0, 6), (1, 6), (3, 5)])

    def test_invalid_entries_return_1_and_valid_ones_apply(self):
        cases = [
            {'priority': 5},
            {'group': 'unknown', 'priority': 5},
            {'group': 'synce', 'priority': 'high'},
            {'group': 'synce'},
        ]
        for bad in cases:
            with self.subTest(entry=bad):
                rc, dpll, _, err = self.apply(
                    board_pins(HPE_1_30),
                    [bad, {'group': 'ptp', 'priority': 6}])
                self.assertEqual(rc, 1)
                self.assertTrue(err)
                self.assertEqual(sorted(dpll.priority_calls),
                                 [(0, 6), (1, 6)])

    def test_lab_config_synce_selectable_on_dell_mux(self):
        """pin_state_synce=selectable reaches the mux SyncE inputs."""
        rc, dpll, out, _ = self.apply(
            board_pins(DELL_1_3_15),
            [{'group': 'synce', 'state': 'selectable'}])
        self.assertEqual(rc, 0)
        self.assertEqual(sorted(dpll.state_calls),
                         [(2, 'selectable'), (3, 'selectable')])
        self.assertNotIn('WARNING', out)


@unittest.skipUnless(_SCRIPT_EXISTS, "Script not present in this distro")
class TestMain(_Base):

    def _run_main(self, content):
        with tempfile.NamedTemporaryFile('w', suffix='.json',
                                         delete=False) as f:
            f.write(content)
            path = f.name
        self.addCleanup(os.unlink, path)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch('sys.argv', ['prog', '--config', path]), \
                redirect_stdout(out), redirect_stderr(err):
            rc = self.mod.main()
        return rc, out.getvalue(), err.getvalue()

    def test_valid_config(self):
        FakeNetlinkDPLL.pins = board_pins(HPE_1_30)
        rc, _, _ = self._run_main(json.dumps([{'group': 'ptp',
                                               'priority': 6}]))
        self.assertEqual(rc, 0)
        self.assertEqual(sorted(FakeNetlinkDPLL.last.priority_calls),
                         [(0, 6), (1, 6)])

    def test_invalid_json(self):
        rc, _, err = self._run_main('{not json')
        self.assertEqual(rc, 1)
        self.assertIn('Failed to read config', err)

    def test_not_a_list(self):
        rc, _, err = self._run_main(json.dumps({'group': 'ptp'}))
        self.assertEqual(rc, 1)
        self.assertIn('JSON array', err)

    def test_empty_list(self):
        rc, out, _ = self._run_main('[]')
        self.assertEqual(rc, 0)
        self.assertIn('nothing to do', out)
        self.assertIsNone(FakeNetlinkDPLL.last)

    def test_missing_file(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch('sys.argv', ['prog', '--config', '/nonexistent']), \
                redirect_stdout(out), redirect_stderr(err):
            rc = self.mod.main()
        self.assertEqual(rc, 1)


if __name__ == '__main__':
    unittest.main()
