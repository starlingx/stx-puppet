#
# Copyright (c) 2025 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#

import io
import json
import os
import shutil
import debian.bullseye.src.bin.parse_sriov as parse_sriov
import sys
import tempfile
import time
import unittest
import yaml
from unittest.mock import call
from unittest.mock import mock_open
from unittest.mock import patch
from unittest.mock import MagicMock


# The sriov_numvfs fail-fast guard (CGTS-107733) only exists in the trixie
# source. bullseye is discontinued and lacks these helpers, so guard-specific
# tests are skipped there. Detection is by attribute presence rather than
# distro name so it stays correct regardless of how the source is selected.
HAS_SRIOV_GUARD = hasattr(parse_sriov, '_write_sriov_numvfs_safe')
requires_sriov_guard = unittest.skipUnless(
    HAS_SRIOV_GUARD,
    'sriov_numvfs fail-fast guard not present in this source (bullseye)')


# PF/VF IRQ affinity. Detected by attribute presence so the
# shared tests stay correct regardless of which distro source is selected.
HAS_IRQ_AFFINITY = hasattr(parse_sriov, '_get_app_cpu_list')
requires_irq_affinity = unittest.skipUnless(
    HAS_IRQ_AFFINITY,
    'SR-IOV IRQ affinity not present in this source (bullseye)')


def valid_python_format_config():
    return {
        'platform::network::interfaces::sriov::sriov_config': {
            'sriov0': {
                'addr': '0000:07:00.0',
                'device_id': '1571',
                'num_vfs': 7,
                'port_name': 'enp0s3',
                'up_requirement': False,
                'vf_config': {
                    '0000:07:02.0': {
                        'addr': '0000:07:02.0',
                        'driver': 'iavf',
                        'max_tx_rate': 1001,
                        'vfnumber': 0,
                        'vf_channels': 4
                    },
                    '0000:07:02.1': {
                        'addr': '0000:07:02.1',
                        'driver': 'iavf'
                    },
                    '0000:07:02.2': {
                        'addr': '0000:07:02.2',
                        'driver': 'vfio-pci',
                        'max_tx_rate': 1002,
                        'vfnumber': 2,
                        'vf_channels': 4
                    },
                    '0000:07:02.3': {
                        'addr': '0000:07:02.3',
                        'driver': 'vfio-pci'
                    },
                    '0000:07:02.4': {
                        'addr': '0000:07:02.4',
                        'driver': 'ixgbevf'
                    },
                    '0000:07:02.5': {
                        'addr': '0000:07:02.5',
                        'driver': 'ixgbevf',
                        'max_tx_rate': 1003,
                        'vfnumber': 5
                    },
                    '0000:07:02.6': {
                        'addr': '0000:07:02.6',
                        'driver': None,
                        'max_tx_rate': 1030,
                        'vfnumber': 6
                    }
                }
            },
            'sriov1': {
                'addr': '0000:05:00.0',
                'device_id': '1572',
                'num_vfs': 6,
                'port_name': 'enp0s8',
                'up_requirement': False,
                'vf_config': {
                    '0000:05:02.0': {
                        'addr': '0000:05:02.0',
                        'driver': 'iavf'
                    },
                    '0000:05:02.1': {
                        'addr': '0000:05:02.1',
                        'driver': 'iavf',
                        'max_tx_rate': 1004,
                        'vfnumber': 1
                    },
                    '0000:05:02.2': {
                        'addr': '0000:05:02.2',
                        'driver': 'vfio-pci'
                    },
                    '0000:05:02.3': {
                        'addr': '0000:05:02.3',
                        'driver': 'vfio-pci',
                        'max_tx_rate': 1005,
                        'vfnumber': 3
                    },
                    '0000:05:02.4': {
                        'addr': '0000:05:02.4',
                        'driver': 'ixgbevf'
                    },
                    '0000:05:02.5': {
                        'addr': '0000:05:02.5',
                        'driver': 'ixgbevf',
                        'max_tx_rate': 1006,
                        'vfnumber': 5,
                        'vf_channels': 2
                    }
                }
            }
        }
    }


# pylint: disable=too-many-instance-attributes
class MockHelper:
    def __init__(self, returncode=0, stdout='', stderr=''):
        self.returncode = returncode
        self.mock_stdout = stdout
        self.mock_stderr = stderr
        self._stdout_backup = None
        self._stringio = None
        self.subprocess_patcher = None
        self.mock_run = None
        self.call_args = []

    def __enter__(self):

        # For stdout
        self._stdout_backup = sys.stdout
        self._stringio = io.StringIO()
        sys.stdout = self._stringio

        # For subprocess.run
        self.subprocess_patcher = patch('debian.bullseye.src.bin.parse_sriov.subprocess.run',
                                         side_effect=self._side_effect)
        self.mock_run = self.subprocess_patcher.start()

        return self

    def __exit__(self, exc_type, exc_value, traceback):
        # Restore stdout
        sys.stdout = self._stdout_backup

        # Stop subprocess patcher
        if self.subprocess_patcher:
            self.subprocess_patcher.stop()

    def _side_effect(self, *args, **kwargs):
        self.call_args.append((args, kwargs))
        mock_result = MagicMock()
        mock_result.returncode = self.returncode
        mock_result.stdout = self.mock_stdout
        mock_result.stderr = self.mock_stderr
        return mock_result

    def get_output(self):
        """Return captured stdout as a list of lines"""
        return self._stringio.getvalue().splitlines()

    def get_output_str(self):
        """Return captured stdout as a single string"""
        return self._stringio.getvalue()

    def get_called_commands(self):
        """Return list of command-line argument lists"""
        return [args[0] for args, _ in self.call_args]


###########################################
# Tests for parse_and_process_sriov_config
class TestParseAndProcessSriovConfig(unittest.TestCase):

    @patch('debian.bullseye.src.bin.parse_sriov._get_vf_netdev',
           side_effect=lambda addr: f'vf_{addr.replace(":", "_").replace(".", "_")}')
    def test_valid_sriov_vf_config(self, _mock_get_vf_netdev):
        data = valid_python_format_config()
        expected_entries = {
            'iavf': [
                '0000:07:02.0', '0000:07:02.1', '0000:05:02.0', '0000:05:02.1'
            ],
            'vfio-pci': [
                '0000:07:02.2', '0000:07:02.3', '0000:05:02.2', '0000:05:02.3'
            ],
            'ixgbevf': [
                '0000:07:02.4', '0000:07:02.5', '0000:05:02.4', '0000:05:02.5'
            ],
            'NONE': [
                '0000:07:02.6'
            ]
        }

        expected_commands = [
            ['/usr/sbin/modprobe', 'iavf'],
            ['/usr/share/starlingx/scripts/dpdk-devbind.py', '--bind=iavf',
             '0000:07:02.0', '0000:07:02.1', '0000:05:02.0', '0000:05:02.1'],
            ['/usr/sbin/modprobe', 'vfio-pci', 'enable_sriov=1', 'disable_idle_d3=1'],
            ['/bin/sh', '-c', 'echo 1 > /sys/module/vfio_pci/parameters/enable_sriov'],
            ['/bin/sh', '-c', 'echo 1 > /sys/module/vfio_pci/parameters/disable_idle_d3'],
            ['/usr/share/starlingx/scripts/dpdk-devbind.py', '--bind=vfio-pci',
             '0000:07:02.2', '0000:07:02.3', '0000:05:02.2', '0000:05:02.3'],
            ['/usr/sbin/modprobe', 'ixgbevf'],
            ['/usr/share/starlingx/scripts/dpdk-devbind.py', '--bind=ixgbevf',
             '0000:07:02.4', '0000:07:02.5', '0000:05:02.4', '0000:05:02.5'],
            ['ip', 'link', 'set', 'enp0s3', 'vf', '0', 'max_tx_rate', '1001'],
            ['ip', 'link', 'set', 'enp0s3', 'vf', '2', 'max_tx_rate', '1002'],
            ['ip', 'link', 'set', 'enp0s3', 'vf', '5', 'max_tx_rate', '1003'],
            ['ip', 'link', 'set', 'enp0s3', 'vf', '6', 'max_tx_rate', '1030'],
            ['ip', 'link', 'set', 'enp0s8', 'vf', '1', 'max_tx_rate', '1004'],
            ['ip', 'link', 'set', 'enp0s8', 'vf', '3', 'max_tx_rate', '1005'],
            ['ip', 'link', 'set', 'enp0s8', 'vf', '5', 'max_tx_rate', '1006'],
            ['/usr/sbin/ethtool', '-L', 'vf_0000_07_02_0', 'combined', '4'],
            ['/usr/sbin/ethtool', '-L', 'vf_0000_05_02_5', 'combined', '2']]

        expected_outputs = [
            'Driver bound: iavf',
            'sriov_vf_bind driver: iavf - VFs:0000:07:02.0 0000:07:02.1 0000:05:02.0 0000:05:02.1',
            'Driver bound: vfio-pci',
            'sriov_vf_bind driver: vfio-pci - VFs:0000:07:02.2 0000:07:02.3 0000:05:02.2 '
            '0000:05:02.3',
            'Driver bound: ixgbevf',
            'sriov_vf_bind driver: ixgbevf - VFs:0000:07:02.4 0000:07:02.5 0000:05:02.4 '
            '0000:05:02.5',
            'Driver Not informed.',
            'IGNORE sriov_vf_bind for VFs:0000:07:02.6',
            'sriov_vf_ratelimit: 1001 port: enp0s3 vf: 0',
            'sriov_vf_ratelimit: 1002 port: enp0s3 vf: 2',
            'sriov_vf_ratelimit: 1003 port: enp0s3 vf: 5',
            'sriov_vf_ratelimit: 1030 port: enp0s3 vf: 6',
            'sriov_vf_ratelimit: 1004 port: enp0s8 vf: 1',
            'sriov_vf_ratelimit: 1005 port: enp0s8 vf: 3',
            'sriov_vf_ratelimit: 1006 port: enp0s8 vf: 5',
            'sriov_vf_channels: 4 vf_addr: 0000:07:02.0 netdev: vf_0000_07_02_0',
            'sriov_vf_channels: 2 vf_addr: 0000:05:02.5 netdev: vf_0000_05_02_5']

        with MockHelper(stdout="") as mock_helper:
            result, entries = parse_sriov.parse_and_process_sriov_config(data)

        # must return TRUE
        self.assertTrue(result)

        # Compare each VF Address for all Drivers
        for driver in expected_entries:
            self.assertEqual(
                sorted(entries.get(driver, [])),
                sorted(expected_entries[driver]),
                msg=f"VF Address mismatched for driver '{driver}'"
            )

        # Check stdout ( ERRORS / LOGS )
        output_lines = mock_helper.get_output()
        print(f'output_lines: {output_lines}')
        self.assertEqual(
            output_lines,
            expected_outputs,
            msg="Output did not match"
        )

        # Check subprocess calls ( Commands executed )
        commands = mock_helper.get_called_commands()
        print(f'commands: {commands}')
        self.assertEqual(
            commands,
            expected_commands,
            msg="Executed commands did not match"
        )

    def test_empty_config(self):
        data = {'platform::network::interfaces::sriov::sriov_config': {}}

        with MockHelper(stdout="") as mock_helper:
            result, entries = parse_sriov.parse_and_process_sriov_config(data)

        # Return True because empty config is valid
        self.assertTrue(result)
        self.assertEqual(entries, [])
        self.assertEqual(mock_helper.get_output(), [])
        self.assertEqual(mock_helper.get_called_commands(), [])

        data = ""
        with MockHelper(stdout="") as mock_helper:
            result, entries = parse_sriov.parse_and_process_sriov_config(data)

        # Return True because empty config is valid
        self.assertTrue(result)
        self.assertEqual(entries, [])
        self.assertEqual(mock_helper.get_output(), [])
        self.assertEqual(mock_helper.get_called_commands(), [])

    def test_invalid_data_type(self):
        data = "string"

        with MockHelper(stdout="") as mock_helper:
            result, entries = parse_sriov.parse_and_process_sriov_config(data)

        # Return False because code will not fail since the config is "empty"
        self.assertFalse(result)
        self.assertEqual(entries, [])
        self.assertIn("Error: data is not a dictionary",
                         mock_helper.get_output_str())
        self.assertEqual(mock_helper.get_called_commands(), [])

    def test_invalid_config_key(self):
        data = {'platform::network::interfaces::sriov::sr_': {}}
        with MockHelper(stdout="") as mock_helper:
            result, entries = parse_sriov.parse_and_process_sriov_config(data)

        # Return True because wrong key is like empty config
        self.assertTrue(result)
        self.assertEqual(entries, [])
        self.assertEqual(mock_helper.get_output(), [])
        self.assertEqual(mock_helper.get_called_commands(), [])

    def test_malformed_data_no_driver_name(self):
        data = {
            'platform::network::interfaces::sriov::sriov_config': {
                'sriov0': {
                    'vf_config': ["Error"]
                }
            }
        }
        with MockHelper(stdout="") as mock_helper:
            result, entries = parse_sriov.parse_and_process_sriov_config(data)

        # Function will return False
        self.assertFalse(result)
        self.assertEqual(entries, [])
        self.assertEqual(mock_helper.get_called_commands(), [])

        self.assertIn("Error: get_sriov_entries: port_name for sriov0 must not be empty",
                      mock_helper.get_output_str())


#####################################################################
# Tests for get_sriov_entries
class TestGetSriovEntries(unittest.TestCase):

    def test_get_sriov_entries(self):
        data = valid_python_format_config()
        sriov_configs = data.get('platform::network::interfaces::sriov::sriov_config', {})
        expected_sriov_entries = {
            'iavf': [
                '0000:07:02.0', '0000:07:02.1', '0000:05:02.0', '0000:05:02.1'],
            'vfio-pci': [
                '0000:07:02.2', '0000:07:02.3', '0000:05:02.2', '0000:05:02.3'],
            'ixgbevf': [
                '0000:07:02.4', '0000:07:02.5', '0000:05:02.4', '0000:05:02.5'],
            'NONE': [
                '0000:07:02.6'
            ]
        }

        expected_rate_entries = [
                {'port': 'enp0s3', 'vfnumber': 0, 'max_tx_rate': 1001},
                {'port': 'enp0s3', 'vfnumber': 2, 'max_tx_rate': 1002},
                {'port': 'enp0s3', 'vfnumber': 5, 'max_tx_rate': 1003},
                {'port': 'enp0s3', 'vfnumber': 6, 'max_tx_rate': 1030},
                {'port': 'enp0s8', 'vfnumber': 1, 'max_tx_rate': 1004},
                {'port': 'enp0s8', 'vfnumber': 3, 'max_tx_rate': 1005},
                {'port': 'enp0s8', 'vfnumber': 5, 'max_tx_rate': 1006}]

        # vf_channels only applies to netdevice drivers (not vfio-pci or NONE)
        expected_channels_entries = [
                {'vf_addr': '0000:05:02.5', 'vf_channels': 2},
                {'vf_addr': '0000:07:02.0', 'vf_channels': 4}]

        with MockHelper(stdout="") as mock_helper:
            result, (entries, rates, channels) = parse_sriov.get_sriov_entries(sriov_configs)

        # check entries
        for driver in expected_sriov_entries:
            self.assertEqual(
                sorted(entries.get(driver, [])),
                sorted(expected_sriov_entries[driver]),
                msg=f"VF Address mismatched for driver '{driver}'"
            )

        # check rates list
        rates_sorted = sorted(rates, key=lambda x: (x['port'], x['vfnumber']))
        self.assertEqual(
            rates_sorted,
            expected_rate_entries,
            msg="Rate list is different")

        # check channels list
        channels_sorted = sorted(channels, key=lambda x: x['vf_addr'])
        self.assertEqual(
            channels_sorted,
            expected_channels_entries,
            msg="Channels list is different")

        # Function will return True
        self.assertTrue(result)
        self.assertEqual(mock_helper.get_output(), [])
        self.assertEqual(mock_helper.get_called_commands(), [])

    def test_get_sriov_entries_non_dict_input_prints_error(self):
        data = "should-be-a-dict"
        with MockHelper(stdout="") as mock_helper:
            result, (entries, rates, channels) = parse_sriov.get_sriov_entries(data)

        # Function will return False
        self.assertFalse(result)
        self.assertEqual(entries, [])
        self.assertEqual(rates, [])
        self.assertEqual(channels, [])
        self.assertIn("Error: get_sriov_entries: sriov_configs must be a dictionary",
                       mock_helper.get_output_str())

    def test_get_sriov_entries_invalid_config_detail_type(self):
        config = {'sriov0': "should-be-a-dict"}
        with MockHelper(stdout="") as mock_helper:
            result, (entries, rates, channels) = parse_sriov.get_sriov_entries(config)

        # Function will return False
        self.assertFalse(result)
        self.assertEqual(entries, [])
        self.assertEqual(rates, [])
        self.assertEqual(channels, [])
        self.assertIn("Error: get_sriov_entries: config_details for sriov0 must be a dictionary",
                      mock_helper.get_output_str())

    def test_get_sriov_entries_missing_port_name(self):
        config = {'sriov0': {'vf_config': ["should-be-a-dict"]}}
        with MockHelper(stdout="") as mock_helper:
            result, (entries, rates, channels) = parse_sriov.get_sriov_entries(config)

        # Function will return False
        self.assertFalse(result)
        self.assertEqual(entries, [])
        self.assertEqual(rates, [])
        self.assertEqual(channels, [])
        self.assertIn("Error: get_sriov_entries: port_name for sriov0 must not be empty",
                       mock_helper.get_output_str())

    def test_get_sriov_entries_invalid_vf_details_type(self):
        config = {
            'sriov0': {
                'port_name': 'eth0',
                'vf_config': {'0000:00:00.1': "should-be-a-dict"}
            }
        }
        with MockHelper(stdout="") as mock_helper:
            result, (entries, rates, channels) = parse_sriov.get_sriov_entries(config)

        # Function will return False
        self.assertFalse(result)
        self.assertEqual(entries, [])
        self.assertEqual(rates, [])
        self.assertEqual(channels, [])
        self.assertIn("Error: get_sriov_entries: vf_details for sriov0 must be a dictionary",
                      mock_helper.get_output_str())


#####################################################################
# Tests for set_max_tx_rate
class TestSetMaxTxRate(unittest.TestCase):

    def test_set_max_tx_rate_failure(self):
        """Test set_max_tx_rate when execute_command always fails."""

        with patch('debian.bullseye.src.bin.parse_sriov.execute_command',
                   return_value=(False, "mock error")) as mock_exec, \
             patch('debian.bullseye.src.bin.parse_sriov.time.sleep', return_value=None), \
             MockHelper(stdout="") as mock_helper:

            result = parse_sriov.set_max_tx_rate("eth0", 3, 1500)

        # Function should retry 5 times
        self.assertEqual(mock_exec.call_count, 5)

        # Must return False since all retries failed
        self.assertFalse(result)

        output_lines = mock_helper.get_output()
        self.assertIn("ERROR: sriov_vf_ratelimit: 1500 port: eth0 vf: 3 msg: mock error",
                      output_lines[-1],
                      msg="Final error message not printed as expected")

    def test_set_max_tx_rate_eventually_succeeds(self):
        """Test set_max_tx_rate succeeds after retries."""

        # Simulate first call fails, second call succeeds
        with patch('debian.bullseye.src.bin.parse_sriov.execute_command',
                   side_effect=[(False, "err1"), (True, "ok")]) as mock_exec, \
             patch('debian.bullseye.src.bin.parse_sriov.time.sleep', return_value=None), \
             MockHelper(stdout="") as mock_helper:

            result = parse_sriov.set_max_tx_rate("eth1", 1, 2000)

        # Function should stop after the successful second call
        self.assertEqual(mock_exec.call_count, 2)

        self.assertTrue(result)

        output_lines = mock_helper.get_output()
        self.assertIn("sriov_vf_ratelimit: 2000 port: eth1 vf: 1",
                      output_lines[-1],
                      msg="Expected success message not printed")


###########################################
# Tests for parse_sriov main function
class TestMainFunction(unittest.TestCase):

    def setUp(self):
        # Patch os.geteuid so main() thinks we are running as root
        self.geteuid_patcher = patch(
            'debian.bullseye.src.bin.parse_sriov.os.geteuid',
            return_value=0
        )
        self.mock_geteuid = self.geteuid_patcher.start()

    def tearDown(self):
        # Stop the os.geteuid patch
        self.geteuid_patcher.stop()

    def test_main_with_valid_json(self):
        data = valid_python_format_config()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tf:
            json.dump(data, tf, indent=3)
            temp_filename = tf.name

        try:
            with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
                 patch('debian.bullseye.src.bin.parse_sriov._get_vf_netdev',
                       side_effect=lambda addr: f'vf_{addr.replace(":", "_").replace(".", "_")}'), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            # entries were already validated in test_valid_sriov_vf_config
            output_lines = mock_helper.get_output()
            commands = mock_helper.get_called_commands()
            self.assertEqual(len(output_lines), 22)
            self.assertEqual(len(commands), 18)

            self.assertEqual(cm.exception.code, 0)

        finally:
            os.remove(temp_filename)

    def test_main_with_valid_yaml(self):
        data = valid_python_format_config()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as tf:
            yaml.dump(data, tf)
            temp_filename = tf.name

        try:
            with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
                 patch('debian.bullseye.src.bin.parse_sriov._get_vf_netdev',
                       side_effect=lambda addr: f'vf_{addr.replace(":", "_").replace(".", "_")}'), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            self.assertEqual(cm.exception.code, 0)

            # entries were already validated in test_valid_sriov_vf_config
            output_lines = mock_helper.get_output()
            commands = mock_helper.get_called_commands()
            self.assertEqual(len(output_lines), 22)
            self.assertEqual(len(commands), 18)
        finally:
            os.remove(temp_filename)

    def test_main_with_empty_yaml(self):
        data = ""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as tf:
            yaml.dump(data, tf)
            temp_filename = tf.name

        try:
            with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            self.assertEqual(cm.exception.code, 0)
            self.assertIn("No SRIOV entries found.",
                          mock_helper.get_output_str())

        finally:
            os.remove(temp_filename)

    def test_main_function_with_invalid_yaml_file(self):
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.yaml', delete=False) as tmp_file:
            # Invalid Yaml format:
            tmp_file.write('bad:\n  - yaml:\n    - :')
            temp_filename = tmp_file.name

        try:
            with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            # Must return Error
            self.assertEqual(cm.exception.code, 1)
            self.assertIn("Error reading or parsing file: ParserError: "
                          "while parsing a block mapping",
                          mock_helper.get_output_str())

        finally:
            os.remove(temp_filename)

    def test_main_function_with_invalid_json_file(self):
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.json', delete=False) as tmp_file:
            tmp_file.write('{ invalid json }')  # malformed JSON
            temp_filename = tmp_file.name

        try:
            with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            # Must return Error
            self.assertEqual(cm.exception.code, 1)
            self.assertIn("Error reading or parsing file: JSONDecodeError: "
                          "Expecting property name enclosed in double quotes",
                          mock_helper.get_output_str())
        finally:
            os.remove(temp_filename)

    def test_main_oserror(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp_file:
            temp_filename = tmp_file.name

        try:
            with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
                 patch("builtins.open", side_effect=OSError("Permission denied")), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            # Must return Error
            self.assertEqual(cm.exception.code, 1)
            self.assertIn("Error reading or parsing file: OSError: Permission denied",
                          mock_helper.get_output_str())
        finally:
            os.remove(temp_filename)

    def test_main_file_not_found(self):
        temp_filename = "/tmp/file_not_found.yaml"

        with patch.object(sys, 'argv', ['parse_sriov', temp_filename]), \
             MockHelper(stdout="") as mock_helper, \
             self.assertRaises(SystemExit) as cm:
            parse_sriov.main()

        # Must return Error
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("Error: File not found:",
                        mock_helper.get_output_str())

    def test_main_with_enable_success(self):
        data = valid_python_format_config()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml',
                                         delete=False) as tf:
            yaml.dump(data, tf)
            temp_filename = tf.name

        try:
            with patch.object(sys, 'argv',
                              ['parse_sriov', 'enable', temp_filename]), \
                 patch('debian.bullseye.src.bin.parse_sriov.enable_sriov_from_data',
                       return_value=True) as mock_enable, \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            self.assertEqual(cm.exception.code, 0)

            mock_enable.assert_called_once()
            called_args = mock_enable.call_args[0][0]
            self.assertIsInstance(called_args, dict)

            output = mock_helper.get_output_str()

            self.assertIn("=== sriov_vf_bind enable: dpdk status ===", output)
            self.assertIn("=== sriov_vf_bind enable: end dpdk status ===", output)

        finally:
            os.remove(temp_filename)

    def test_main_with_enable_failure(self):
        data = valid_python_format_config()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json',
                                         delete=False) as tf:
            json.dump(data, tf, indent=3)
            temp_filename = tf.name

        try:
            with patch.object(sys, 'argv',
                              ['parse_sriov', 'enable', temp_filename]), \
                 patch('debian.bullseye.src.bin.parse_sriov.enable_sriov_from_data',
                       return_value=False), \
                 MockHelper(stdout="") as mock_helper, \
                 self.assertRaises(SystemExit) as cm:
                parse_sriov.main()

            self.assertEqual(cm.exception.code, 1)
            output = mock_helper.get_output_str()

            self.assertIn("=== sriov_vf_bind enable: dpdk status ===", output)
            self.assertIn("=== sriov_vf_bind enable: end dpdk status ===", output)

        finally:
            os.remove(temp_filename)


#####################################################################
# Tests for enable_sriov_from_data / enable_sriov_from_configs
class TestEnableSriovFunctions(unittest.TestCase):

    def test_enable_sriov_from_data_valid(self):
        data = {
            'platform::network::interfaces::sriov::sriov_config': {
                'pf0': {
                    'addr': '0000:07:00.0',
                    'num_vfs': 4,
                    'up_requirement': False,
                },
                'pf1': {
                    'addr': '0000:08:00.0',
                    'num_vfs': 8,
                    'up_requirement': True,
                },
            }
        }

        sriov_cfg = data.get(
            'platform::network::interfaces::sriov::sriov_config', {}
        )

        with patch('debian.bullseye.src.bin.parse_sriov.enable_sriov_from_configs',
                   return_value=True) as mock_enable, \
             MockHelper(stdout='') as mock_helper:

            result = parse_sriov.enable_sriov_from_data(data)

        self.assertTrue(result)
        mock_enable.assert_called_once_with(sriov_cfg)
        self.assertEqual(mock_helper.get_output(), [])

    def test_enable_sriov_from_data_empty_or_missing(self):
        data = {}
        with patch('debian.bullseye.src.bin.parse_sriov.enable_sriov_from_configs') \
                as mock_enable, \
             MockHelper(stdout='') as mock_helper:
            result = parse_sriov.enable_sriov_from_data(data)

        self.assertTrue(result)
        mock_enable.assert_not_called()
        self.assertEqual(mock_helper.get_output(), [])

        data = {
            'platform::network::interfaces::sriov::sriov_config': {}
        }
        with patch('debian.bullseye.src.bin.parse_sriov.enable_sriov_from_configs') \
                as mock_enable, \
             MockHelper(stdout='') as mock_helper:
            result = parse_sriov.enable_sriov_from_data(data)

        self.assertTrue(result)
        mock_enable.assert_not_called()
        self.assertEqual(mock_helper.get_output(), [])

    def test_enable_sriov_from_data_invalid_type(self):
        data = 'not-a-dict'

        with MockHelper(stdout='') as mock_helper:
            result = parse_sriov.enable_sriov_from_data(data)

        self.assertFalse(result)
        self.assertIn('Error: data is not a dictionary: str',
                      mock_helper.get_output_str())

    def test_enable_sriov_from_configs_success(self):
        sriov_configs = {
            'pf0': {
                'addr': '0000:07:00.0',
                'num_vfs': 4,
                'up_requirement': False,
            },
            'pf1': {
                'addr': '0000:08:00.0',
                'num_vfs': 8,
                'up_requirement': True,
            },
        }

        with patch('debian.bullseye.src.bin.parse_sriov._enable_sriov_for_pf',
                   return_value=True) as mock_pf, \
             MockHelper(stdout='') as mock_helper:

            result = parse_sriov.enable_sriov_from_configs(sriov_configs)

        self.assertTrue(result)
        # Deve chamar uma vez por PF
        self.assertEqual(mock_pf.call_count, 2)
        mock_pf.assert_any_call('0000:07:00.0', 4, False, sriov_name='pf0')
        mock_pf.assert_any_call('0000:08:00.0', 8, True, sriov_name='pf1')
        self.assertEqual(mock_helper.get_output(), [])

    def test_enable_sriov_from_configs_missing_addr(self):
        sriov_configs = {
            'pf0': {
                'num_vfs': 4,
                'up_requirement': False,
            }
        }

        with patch('debian.bullseye.src.bin.parse_sriov._enable_sriov_for_pf') as mock_pf, \
             MockHelper(stdout='') as mock_helper:

            result = parse_sriov.enable_sriov_from_configs(sriov_configs)

        self.assertFalse(result)
        mock_pf.assert_not_called()
        self.assertIn(
            "ERROR: sriov_enable: missing 'addr' for 'pf0' "
            '(PF PCI address required)',
            mock_helper.get_output_str()
        )

    def test_enable_sriov_from_configs_invalid_entry_type(self):
        sriov_configs = {
            'pf0': 'invalid'
        }

        with patch('debian.bullseye.src.bin.parse_sriov._enable_sriov_for_pf') as mock_pf, \
             MockHelper(stdout='') as mock_helper:

            result = parse_sriov.enable_sriov_from_configs(sriov_configs)

        self.assertFalse(result)
        mock_pf.assert_not_called()
        self.assertIn(
            "ERROR: sriov_enable: config for 'pf0' must be a dictionary",
            mock_helper.get_output_str()
        )

    def test_enable_sriov_from_configs_partial_failure(self):
        sriov_configs = {
            'pf0': {
                'addr': '0000:07:00.0',
                'num_vfs': 4,
                'up_requirement': False,
            },
            'pf1': {
                'addr': '0000:08:00.0',
                'num_vfs': 8,
                'up_requirement': True,
            },
        }

        side_effect = [
            True,
            False,
        ]

        with patch('debian.bullseye.src.bin.parse_sriov._enable_sriov_for_pf',
                   side_effect=side_effect) as mock_pf, \
             MockHelper(stdout='') as mock_helper:

            result = parse_sriov.enable_sriov_from_configs(sriov_configs)

        self.assertFalse(result)
        self.assertEqual(mock_pf.call_count, 2)
        mock_pf.assert_any_call('0000:07:00.0', 4, False, sriov_name='pf0')
        mock_pf.assert_any_call('0000:08:00.0', 8, True, sriov_name='pf1')
        self.assertEqual(mock_helper.get_output(), [])


class TestEnableSriovSkipWhenAlreadyConfigured(unittest.TestCase):

    def test_enable_sriov_skips_when_num_vfs_already_set(self):
        pci_addr = '0000:07:00.0'
        num_vfs = 4

        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=num_vfs) as mock_read, \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file') as mock_write, \
             patch('debian.bullseye.src.bin.parse_sriov._ensure_pf_netdevs_up') as mock_up, \
             MockHelper(stdout='') as mock_helper:

            result = parse_sriov._enable_sriov_for_pf(  # pylint: disable=protected-access
                pci_addr=pci_addr,
                num_vfs=num_vfs,
                up_requirement=True,
                sriov_name='pf0'
            )

        self.assertTrue(result)
        mock_read.assert_called_once_with(
            f"/sys/bus/pci/devices/{pci_addr}/sriov_numvfs")

        mock_up.assert_not_called()
        mock_write.assert_not_called()

        self.assertIn(
            f"PF {pci_addr}: sriov_numvfs already set to {num_vfs}, skipping",
            mock_helper.get_output_str()
        )


#####################################################################
# Tests for reset_orphaned_sriov_vfs
class TestResetOrphanedSriovVfs(unittest.TestCase):

    @requires_sriov_guard
    @patch('sys.stdout', new_callable=io.StringIO)
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isdir', return_value=True)
    @patch('debian.bullseye.src.bin.parse_sriov.os.listdir',
           return_value=['enp13s0f0', 'enp13s0f2', 'lo'])
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isfile')
    @patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file')
    @patch('debian.bullseye.src.bin.parse_sriov.os.readlink')
    @patch('debian.bullseye.src.bin.parse_sriov._write_sriov_numvfs_safe',
           return_value=True)
    def test_resets_orphaned_vfs(  # pylint: disable=too-many-arguments
            self, mock_write, mock_readlink,
            mock_read, mock_isfile,
            _mock_listdir, _mock_isdir,
            mock_stdout):
        """VFs on a PF not in config should be reset to 0."""
        def isfile_side_effect(path):
            return 'sriov_numvfs' in path and 'lo' not in path

        def read_side_effect(path):
            if 'enp13s0f0' in path:
                return 1
            if 'enp13s0f2' in path:
                return 0
            return None

        def readlink_side_effect(path):
            if 'enp13s0f0' in path:
                return '../../../0000:0d:00.0'
            if 'enp13s0f2' in path:
                return '../../../0000:0d:00.2'
            return ''

        mock_isfile.side_effect = isfile_side_effect
        mock_read.side_effect = read_side_effect
        mock_readlink.side_effect = readlink_side_effect

        result = parse_sriov.reset_orphaned_sriov_vfs({})

        self.assertTrue(result)
        # Only enp13s0f0 has VFs > 0 and is not in config. The reset now goes
        # through the fail-fast guard _write_sriov_numvfs_safe(path, 0, pci).
        mock_write.assert_called_once_with(
            '/sys/class/net/enp13s0f0/device/sriov_numvfs', 0,
            '0000:0d:00.0', label='0000:0d:00.0 (enp13s0f0)')
        self.assertIn("Resetting orphaned SR-IOV VFs on PF 0000:0d:00.0",
                      mock_stdout.getvalue())

    @requires_sriov_guard
    @patch('sys.stdout', new_callable=io.StringIO)
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isdir', return_value=True)
    @patch('debian.bullseye.src.bin.parse_sriov.os.listdir',
           return_value=['enp13s0f0'])
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isfile',
           return_value=True)
    @patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
           return_value=32)
    @patch('debian.bullseye.src.bin.parse_sriov.os.readlink',
           return_value='../../../0000:0d:00.0')
    @patch('debian.bullseye.src.bin.parse_sriov._write_sriov_numvfs_safe',
           return_value=True)
    def test_skips_configured_pf(  # pylint: disable=too-many-arguments
            self, mock_write, _mock_readlink,
            _mock_read, _mock_isfile,
            _mock_listdir, _mock_isdir,
            mock_stdout):
        """PFs that are in the config should NOT be reset."""
        sriov_configs = {
            'sriov0': {
                'addr': '0000:0d:00.0',
                'num_vfs': 32,
                'port_name': 'enp13s0f0',
                'up_requirement': False,
                'vf_config': {}
            }
        }

        result = parse_sriov.reset_orphaned_sriov_vfs(sriov_configs)

        self.assertTrue(result)
        mock_write.assert_not_called()
        self.assertEqual(mock_stdout.getvalue(), "")

    @patch('sys.stdout', new_callable=io.StringIO)
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isdir',
           return_value=False)
    def test_no_sysfs_net_dir(self, _mock_isdir, mock_stdout):
        """When /sys/class/net doesn't exist, return True (no-op)."""
        result = parse_sriov.reset_orphaned_sriov_vfs({})

        self.assertTrue(result)
        self.assertEqual(mock_stdout.getvalue(), "")

    @requires_sriov_guard
    @patch('sys.stdout', new_callable=io.StringIO)
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isdir', return_value=True)
    @patch('debian.bullseye.src.bin.parse_sriov.os.listdir',
           return_value=['enp13s0f0'])
    @patch('debian.bullseye.src.bin.parse_sriov.os.path.isfile',
           return_value=True)
    @patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
           return_value=1)
    @patch('debian.bullseye.src.bin.parse_sriov.os.readlink',
           return_value='../../../0000:0d:00.0')
    @patch('debian.bullseye.src.bin.parse_sriov._write_sriov_numvfs_safe',
           return_value=False)
    def test_write_failure_returns_false(  # pylint: disable=too-many-arguments
            self, _mock_write,
            _mock_readlink, _mock_read,
            _mock_isfile, _mock_listdir,
            _mock_isdir, mock_stdout):
        """When writing 0 to sriov_numvfs fails, return False."""
        result = parse_sriov.reset_orphaned_sriov_vfs({})

        self.assertFalse(result)
        self.assertIn("ERROR: Failed to reset sriov_numvfs",
                      mock_stdout.getvalue())


class TestParseAndProcessWithOrphanReset(unittest.TestCase):

    @patch('debian.bullseye.src.bin.parse_sriov.reset_orphaned_sriov_vfs',
           return_value=True)
    def test_empty_config_calls_orphan_reset(self, mock_reset):
        """Empty config should still trigger orphaned VF reset."""
        data = {'platform::network::interfaces::sriov::sriov_config': {}}

        result, _ = parse_sriov.parse_and_process_sriov_config(data)

        self.assertTrue(result)
        mock_reset.assert_called_once_with({})

    @patch('debian.bullseye.src.bin.parse_sriov.reset_orphaned_sriov_vfs',
           return_value=True)
    def test_none_data_calls_orphan_reset(self, mock_reset):
        """None/empty data should trigger orphaned VF reset."""
        result, _ = parse_sriov.parse_and_process_sriov_config("")

        self.assertTrue(result)
        mock_reset.assert_called_once_with({})

    @patch('debian.bullseye.src.bin.parse_sriov._get_vf_netdev',
           side_effect=lambda addr: f'vf_{addr.replace(":", "_").replace(".", "_")}')
    @patch('debian.bullseye.src.bin.parse_sriov.subprocess.run')
    @patch('debian.bullseye.src.bin.parse_sriov.reset_orphaned_sriov_vfs',
           return_value=True)
    def test_valid_config_calls_orphan_reset_with_config(self, mock_reset,
                                                         mock_run,
                                                         _mock_get_vf_netdev):
        """Valid config should pass sriov_configs to orphan reset."""
        mock_run.return_value = MagicMock(returncode=0, stdout='', stderr='')
        data = valid_python_format_config()
        expected_configs = data[
            'platform::network::interfaces::sriov::sriov_config']

        result, _ = parse_sriov.parse_and_process_sriov_config(data)

        self.assertTrue(result)
        mock_reset.assert_called_once_with(expected_configs)


#####################################################################
# Tests for the sriov_numvfs fail-fast guard (CGTS-107733, trixie only)
#
# These cover the helpers that prevent `echo N > sriov_numvfs` from hanging
# when a VF is bound to vfio-pci and still held open by a userspace process
# (e.g. a DPDK dataplane). The whole group is skipped on sources that lack the
# guard (bullseye) via @requires_sriov_guard at the class level.


@requires_sriov_guard
class TestVfsInUse(unittest.TestCase):
    """_vfs_in_use: detect VFs bound to vfio-pci and held open."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        # Redirect the module's sysfs/devfs roots into the temp tree.
        self._orig_pci = parse_sriov.SYS_BUS_PCI_DEVICES
        self._orig_vfio = parse_sriov.DEV_VFIO
        parse_sriov.SYS_BUS_PCI_DEVICES = os.path.join(self.root, 'pci')
        parse_sriov.DEV_VFIO = os.path.join(self.root, 'vfio')
        os.makedirs(parse_sriov.SYS_BUS_PCI_DEVICES)
        os.makedirs(parse_sriov.DEV_VFIO)

    def tearDown(self):
        parse_sriov.SYS_BUS_PCI_DEVICES = self._orig_pci
        parse_sriov.DEV_VFIO = self._orig_vfio
        shutil.rmtree(self.root, ignore_errors=True)

    def _make_pf(self, pf, vf_specs):
        """Create a fake PF with VFs. vf_specs: list of (driver, group)."""
        pcidir = parse_sriov.SYS_BUS_PCI_DEVICES
        pfdir = os.path.join(pcidir, pf)
        os.makedirs(pfdir)
        for i, (driver, group) in enumerate(vf_specs):
            bdf = '%s-vf%d' % (pf, i)
            vfdir = os.path.join(pcidir, bdf)
            os.makedirs(vfdir)
            os.symlink(vfdir, os.path.join(pfdir, 'virtfn%d' % i))
            if driver:
                drvdir = os.path.join(self.root, 'drivers', driver)
                os.makedirs(drvdir, exist_ok=True)
                os.symlink(drvdir, os.path.join(vfdir, 'driver'))
            grpdir = os.path.join(self.root, 'groups', str(group))
            os.makedirs(grpdir, exist_ok=True)
            os.symlink(grpdir, os.path.join(vfdir, 'iommu_group'))
            node = os.path.join(parse_sriov.DEV_VFIO, str(group))
            if not os.path.exists(node):
                open(node, 'w').close()

    def test_no_vfs_returns_empty(self):
        self._make_pf('0000:aa:00.0', [])
        self.assertEqual(parse_sriov._vfs_in_use('0000:aa:00.0'), [])

    def test_vfio_vf_not_held_returns_empty(self):
        self._make_pf('0000:bb:00.0', [('vfio-pci', 11), ('vfio-pci', 12)])
        with patch('debian.bullseye.src.bin.parse_sriov._vfio_node_in_use',
                   return_value=None):
            self.assertEqual(parse_sriov._vfs_in_use('0000:bb:00.0'), [])

    def test_non_vfio_driver_ignored(self):
        self._make_pf('0000:cc:00.0', [('iavf', 21), ('ixgbevf', 22)])
        # Even if a holder existed, non-vfio VFs are never considered in use.
        with patch('debian.bullseye.src.bin.parse_sriov._vfio_node_in_use',
                   return_value='pid=1 comm=x fd=y'):
            self.assertEqual(parse_sriov._vfs_in_use('0000:cc:00.0'), [])

    def test_vfio_vf_held_is_reported(self):
        self._make_pf('0000:dd:00.0', [('vfio-pci', 31), ('iavf', 32)])

        def holder(group):
            return 'pid=999 comm=dpdk fd=/x' if str(group) == '31' else None

        with patch('debian.bullseye.src.bin.parse_sriov._vfio_node_in_use',
                   side_effect=holder):
            in_use = parse_sriov._vfs_in_use('0000:dd:00.0')
        self.assertEqual(len(in_use), 1)
        self.assertIn('0000:dd:00.0-vf0', in_use[0])
        self.assertIn('group 31', in_use[0])
        self.assertIn('pid=999', in_use[0])

    def test_missing_pf_returns_empty(self):
        self.assertEqual(parse_sriov._vfs_in_use('0000:ee:00.0'), [])


@requires_sriov_guard
class TestWriteIntToFileTimed(unittest.TestCase):
    """_write_int_to_file_timed: never block; fail fast on timeout."""

    def setUp(self):
        self.root = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_successful_write(self):
        path = os.path.join(self.root, 'numvfs')
        with open(path, 'w') as f:
            f.write('0')
        with MockHelper(stdout=''):
            ok = parse_sriov._write_int_to_file_timed(path, 8, timeout=5)
        self.assertTrue(ok)
        with open(path) as f:
            self.assertEqual(f.read().strip(), '8')

    def test_write_to_bad_path_fails(self):
        bad = os.path.join(self.root, 'nope', 'numvfs')
        with MockHelper(stdout=''):
            ok = parse_sriov._write_int_to_file_timed(bad, 8, timeout=5)
        self.assertFalse(ok)

    def test_timeout_backstop(self):
        """A write that blocks (FIFO with no reader) must time out, not hang."""
        fifo = os.path.join(self.root, 'blocking_fifo')
        os.mkfifo(fifo)
        start = time.time()
        with MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._write_int_to_file_timed(fifo, 0, timeout=2)
        elapsed = time.time() - start
        self.assertFalse(ok)
        # Should give up near the timeout, not block indefinitely.
        self.assertLess(elapsed, 10)
        self.assertGreaterEqual(elapsed, 2)
        self.assertIn('timeout', mock_helper.get_output_str().lower())

    def test_fork_failure_falls_back_to_plain_write(self):
        path = os.path.join(self.root, 'numvfs')
        with patch('debian.bullseye.src.bin.parse_sriov.os.fork',
                   side_effect=OSError('no fork')), \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file',
                   return_value=True) as mock_plain, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._write_int_to_file_timed(path, 4, timeout=5)
        self.assertTrue(ok)
        mock_plain.assert_called_once_with(path, 4)
        self.assertIn('fork failed', mock_helper.get_output_str())


@requires_sriov_guard
class TestWriteSriovNumvfsSafe(unittest.TestCase):
    """_write_sriov_numvfs_safe: skip/apply/refuse decision logic."""

    def test_no_change_is_noop(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=8), \
             patch('debian.bullseye.src.bin.parse_sriov._vfs_in_use') as mock_inuse, \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file_timed') \
                as mock_timed, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._write_sriov_numvfs_safe('/x/numvfs', 8, '0000:07:00.0')
        self.assertTrue(ok)
        mock_inuse.assert_not_called()
        mock_timed.assert_not_called()
        self.assertIn('already set to 8', mock_helper.get_output_str())

    def test_refuse_when_vf_in_use(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=4), \
             patch('debian.bullseye.src.bin.parse_sriov._vfs_in_use',
                   return_value=['VF 0000:07:02.6 (group 31) held by [pid=999 comm=dpdk]']), \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file_timed') \
                as mock_timed, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._write_sriov_numvfs_safe(
                '/x/numvfs', 8, '0000:07:00.0', label='0000:07:00.0 (pf0)')
        self.assertFalse(ok)
        # Must NOT attempt any sysfs write when a VF is in use.
        mock_timed.assert_not_called()
        out = mock_helper.get_output_str()
        self.assertIn('refusing to change sriov_numvfs', out)
        self.assertIn('pid=999', out)

    def test_safe_change_applies_teardown_then_set(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=4), \
             patch('debian.bullseye.src.bin.parse_sriov._vfs_in_use',
                   return_value=[]), \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file_timed',
                   return_value=True) as mock_timed, \
             MockHelper(stdout=''):
            ok = parse_sriov._write_sriov_numvfs_safe('/x/numvfs', 8, '0000:07:00.0')
        self.assertTrue(ok)
        # current!=0 and target!=0 -> write 0 first, then the new count.
        self.assertEqual(
            mock_timed.call_args_list,
            [call('/x/numvfs', 0), call('/x/numvfs', 8)])

    def test_set_from_zero_skips_teardown(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=0), \
             patch('debian.bullseye.src.bin.parse_sriov._vfs_in_use',
                   return_value=[]), \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file_timed',
                   return_value=True) as mock_timed, \
             MockHelper(stdout=''):
            ok = parse_sriov._write_sriov_numvfs_safe('/x/numvfs', 8, '0000:07:00.0')
        self.assertTrue(ok)
        # current==0 -> no teardown write, only the set.
        mock_timed.assert_called_once_with('/x/numvfs', 8)

    def test_reset_to_zero_only_tears_down(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=8), \
             patch('debian.bullseye.src.bin.parse_sriov._vfs_in_use',
                   return_value=[]), \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file_timed',
                   return_value=True) as mock_timed, \
             MockHelper(stdout=''):
            ok = parse_sriov._write_sriov_numvfs_safe('/x/numvfs', 0, '0000:07:00.0')
        self.assertTrue(ok)
        # target 0 -> only the teardown write, no set.
        mock_timed.assert_called_once_with('/x/numvfs', 0)

    def test_teardown_write_failure_returns_false(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=4), \
             patch('debian.bullseye.src.bin.parse_sriov._vfs_in_use',
                   return_value=[]), \
             patch('debian.bullseye.src.bin.parse_sriov._write_int_to_file_timed',
                   return_value=False), \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._write_sriov_numvfs_safe('/x/numvfs', 8, '0000:07:00.0')
        self.assertFalse(ok)
        self.assertIn("Failed to write 0", mock_helper.get_output_str())


@requires_sriov_guard
class TestEnableSriovForPfGuard(unittest.TestCase):
    """_enable_sriov_for_pf must fail fast (return False) when the guard refuses."""

    def test_enable_refuses_when_vf_in_use(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=4), \
             patch('debian.bullseye.src.bin.parse_sriov._ensure_pf_netdevs_up',
                   return_value=True), \
             patch('debian.bullseye.src.bin.parse_sriov._write_sriov_numvfs_safe',
                   return_value=False) as mock_safe, \
             MockHelper(stdout=''):
            ok = parse_sriov._enable_sriov_for_pf(
                '0000:07:00.0', 8, up_requirement=False, sriov_name='pf0')
        self.assertFalse(ok)
        mock_safe.assert_called_once_with(
            '/sys/bus/pci/devices/0000:07:00.0/sriov_numvfs', 8,
            '0000:07:00.0', label='0000:07:00.0 (pf0)')

    def test_enable_succeeds_when_guard_allows(self):
        with patch('debian.bullseye.src.bin.parse_sriov._read_int_from_file',
                   return_value=0), \
             patch('debian.bullseye.src.bin.parse_sriov._ensure_pf_netdevs_up',
                   return_value=True), \
             patch('debian.bullseye.src.bin.parse_sriov._write_sriov_numvfs_safe',
                   return_value=True) as mock_safe, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._enable_sriov_for_pf(
                '0000:07:00.0', 8, up_requirement=False, sriov_name='pf0')
        self.assertTrue(ok)
        mock_safe.assert_called_once()
        self.assertIn('configured sriov_numvfs=8', mock_helper.get_output_str())


###########################################
# Tests for SR-IOV PF/VF IRQ affinity (Trixie only)
#
PREFIX = 'debian.bullseye.src.bin.parse_sriov'


@requires_irq_affinity
class TestAffinityHelpers(unittest.TestCase):
    """helpers: cpulist parsing and affinity-list assembly."""

    def test_returns_cpu_list_string(self):
        """A valid 'application_cpu_list' is returned unchanged."""
        cfg = {'addr': '0000:07:00.0', 'port_name': 'enp0s3',
               'application_cpu_list': '23,87'}
        self.assertEqual(parse_sriov._get_app_cpu_list(cfg), '23,87')

    def test_returns_range_cpu_list_string(self):
        self.assertEqual(
            parse_sriov._get_app_cpu_list(
                {'application_cpu_list': '2-15,34-47'}),
            '2-15,34-47')

    def test_app_cpu_list_strips_quotes_and_whitespace(self):
        self.assertEqual(
            parse_sriov._get_app_cpu_list(
                {'application_cpu_list': " '23,87' "}),
            '23,87')

    def test_app_cpu_list_strips_embedded_double_quotes(self):
        # sysinv writes the cpulist with embedded double quotes ('"23,87"')
        # so it stays a string through a YAML rewrite during upgrade.
        self.assertEqual(
            parse_sriov._get_app_cpu_list(
                {'application_cpu_list': '"23,87"'}),
            '23,87')

    def test_app_cpu_list_missing_is_none(self):
        self.assertIsNone(parse_sriov._get_app_cpu_list({}))

    def test_app_cpu_list_empty_is_none(self):
        self.assertIsNone(
            parse_sriov._get_app_cpu_list({'application_cpu_list': ''}))

    def test_app_cpu_list_non_string_rejected(self):
        # An unquoted cpulist (23,87) is read by puppet's YAML as int 2387.
        self.assertIsNone(
            parse_sriov._get_app_cpu_list({'application_cpu_list': 2387}))

    def test_pf_affinity_list_skips_entries_without_addr(self):
        cfgs = {'pf0': {'application_cpu_list': '23,87'},
                'pf1': {'addr': '0000:05:00.0',
                        'application_cpu_list': '1,2'}}
        self.assertEqual(
            parse_sriov._get_pf_affinity_list(cfgs),
            [{'pf_addr': '0000:05:00.0', 'cpu_list': '1,2'}])

    def test_pf_affinity_list_bad_input(self):
        self.assertEqual(parse_sriov._get_pf_affinity_list({}), [])
        self.assertEqual(parse_sriov._get_pf_affinity_list(None), [])

    def test_collect_vf_affinity_netdevice_included(self):
        self.assertEqual(
            parse_sriov._collect_vf_affinity('0000:07:02.0', 'iavf', '23,87'),
            [{'vf_addr': '0000:07:02.0', 'cpu_list': '23,87'}])

    def test_collect_vf_affinity_none_driver_included(self):
        self.assertEqual(
            parse_sriov._collect_vf_affinity(
                '0000:07:02.6', parse_sriov.DRIVER_NONE, '23,87'),
            [{'vf_addr': '0000:07:02.6', 'cpu_list': '23,87'}])

    def test_collect_vf_affinity_vfio_excluded(self):
        self.assertEqual(
            parse_sriov._collect_vf_affinity(
                '0000:07:02.2', parse_sriov.DRIVER_VFIO, '23,87'),
            [])


@requires_irq_affinity
class TestAffinityMocked(unittest.TestCase):
    """Affinity against mocked filesystem calls (no real files).

    The sysfs/procfs layout is simulated by patching os.path.isdir,
    os.path.exists, os.listdir and open() to return canned values:
      /sys/bus/pci/devices/<bdf>/{irq,msi_irqs/*}
      /proc/irq/<n>/smp_affinity_list
    open() is patched with mock_open so writes can be asserted on the
    mock's handle rather than read back from disk.
    """

    def test_collect_irqs_legacy_and_msi(self):
        devdir = '/sys/bus/pci/devices/0000:07:00.0'

        def fake_exists(path):
            return path == os.path.join(devdir, 'irq')

        def fake_isdir(path):
            return path == os.path.join(devdir, 'msi_irqs')

        m = mock_open(read_data='11\n')
        with patch(f'{PREFIX}.os.path.exists', side_effect=fake_exists), \
             patch(f'{PREFIX}.os.path.isdir', side_effect=fake_isdir), \
             patch(f'{PREFIX}.os.listdir',
                   return_value=['30', '31', 'name']), \
             patch(f'{PREFIX}.open', m, create=True):
            self.assertEqual(parse_sriov._collect_irqs(devdir), {11, 30, 31})

    def test_collect_irqs_legacy_zero_ignored(self):
        devdir = '/sys/bus/pci/devices/0000:07:00.0'
        m = mock_open(read_data='0\n')
        with patch(f'{PREFIX}.os.path.exists',
                   side_effect=lambda p: p.endswith('/irq')), \
             patch(f'{PREFIX}.os.path.isdir', return_value=False), \
             patch(f'{PREFIX}.open', m, create=True):
            self.assertEqual(parse_sriov._collect_irqs(devdir), set())

    def test_collect_irqs_msi_only(self):
        devdir = '/sys/bus/pci/devices/0000:07:00.0'
        with patch(f'{PREFIX}.os.path.exists', return_value=False), \
             patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}.os.listdir', return_value=['5', '6', '7']):
            self.assertEqual(parse_sriov._collect_irqs(devdir), {5, 6, 7})

    def test_affine_pci_irqs_writes_each_irq(self):
        m = mock_open()
        with patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}._collect_irqs', return_value={11, 12}), \
             patch(f'{PREFIX}.os.path.exists', return_value=True), \
             patch(f'{PREFIX}.open', m, create=True):
            results = parse_sriov.affine_pci_irqs('0000:07:00.0', '23,87')
        self.assertEqual(results, {11: True, 12: True})
        # Both IRQs were written with the requested cpulist.
        m().write.assert_has_calls([call('23,87'), call('23,87')])
        self.assertEqual(m().write.call_count, 2)

    def test_affine_pci_irqs_skips_inactive_vector(self):
        # irq 11 has a /proc/irq node; irq 12 does not (inactive vector).
        def fake_exists(path):
            return path == '/proc/irq/11/smp_affinity_list'

        m = mock_open()
        with patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}._collect_irqs', return_value={11, 12}), \
             patch(f'{PREFIX}.os.path.exists', side_effect=fake_exists), \
             patch(f'{PREFIX}.open', m, create=True):
            results = parse_sriov.affine_pci_irqs('0000:07:00.0', '23,87')
        self.assertIs(results[11], True)
        # silently skipped.
        self.assertNotIn(12, results)
        m().write.assert_called_once_with('23,87')

    def test_affine_pci_irqs_write_oserror_reported(self):
        m = mock_open()
        m().write.side_effect = OSError('denied')
        with patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}._collect_irqs', return_value={11}), \
             patch(f'{PREFIX}.os.path.exists', return_value=True), \
             patch(f'{PREFIX}.open', m, create=True):
            results = parse_sriov.affine_pci_irqs('0000:07:00.0', '23,87')
        self.assertTrue(results[11].startswith('failed'))

    def test_affine_pci_irqs_enospc_is_warning(self):
        import errno
        m = mock_open()
        m().write.side_effect = OSError(errno.ENOSPC,
                                        'No space left on device')
        with patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}._collect_irqs', return_value={11}), \
             patch(f'{PREFIX}.os.path.exists', return_value=True), \
             patch(f'{PREFIX}.open', m, create=True):
            results = parse_sriov.affine_pci_irqs('0000:07:00.0', '23,87')
        self.assertTrue(results[11].startswith('warning'))

    def test_affinity_error_status_warnings(self):
        """Errors that only concern the individual IRQ are warnings."""
        import errno
        for err_no, text in [(errno.ENOSPC, 'no vectors available'),
                             (errno.ENOENT, 'IRQ no longer exists'),
                             (errno.EIO, 'IRQ not settable')]:
            status = parse_sriov._affinity_error_status(
                OSError(err_no, os.strerror(err_no)))
            self.assertTrue(status.startswith('warning'), msg=status)
            self.assertIn(text, status)

    def test_affinity_error_status_failures(self):
        """EINVAL (bad/offline cpulist) and errors without an errno fail."""
        import errno
        for err in [OSError(errno.EINVAL, os.strerror(errno.EINVAL)),
                    OSError(errno.EPERM, os.strerror(errno.EPERM)),
                    OSError('denied')]:
            status = parse_sriov._affinity_error_status(err)
            self.assertTrue(status.startswith('failed'), msg=status)

    def test_affine_vf_irqs_eio_is_warning(self):
        import errno
        m = mock_open()
        m().write.side_effect = OSError(errno.EIO, 'Input/output error')
        with patch(f'{PREFIX}._driver_of_pci', return_value='iavf'), \
             patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}._collect_irqs', return_value={21}), \
             patch(f'{PREFIX}.os.path.exists', return_value=True), \
             patch(f'{PREFIX}.open', m, create=True):
            results = parse_sriov.affine_vf_irqs('0000:07:02.0', '23,87')
        self.assertTrue(results[21].startswith('warning'))

    def test_affine_vfs_einval_fails(self):
        with patch(f'{PREFIX}.affine_vf_irqs',
                   return_value={21: 'failed: [Errno 22] Invalid argument'}), \
             MockHelper(stdout=''):
            ok = parse_sriov.affine_vfs(
                [{'vf_addr': '0000:07:02.0', 'cpu_list': '23,87'}])
        self.assertFalse(ok)

    def test_affine_pfs_enospc_does_not_fail(self):
        with patch(f'{PREFIX}.affine_pci_irqs',
                   return_value={11: 'warning: affinity not applied'}):
            ok = parse_sriov.affine_pfs(
                [{'pf_addr': '0000:07:00.0', 'cpu_list': '23,87'}])
        self.assertTrue(ok)

    def test_affine_pci_irqs_raises_when_device_missing(self):
        with patch(f'{PREFIX}.os.path.isdir', return_value=False):
            with self.assertRaises(FileNotFoundError):
                parse_sriov.affine_pci_irqs('0000:99:00.0', '23,87')

    def test_affine_vf_irqs_writes_bound_vf(self):
        m = mock_open()
        with patch(f'{PREFIX}._driver_of_pci', return_value='iavf'), \
             patch(f'{PREFIX}.os.path.isdir', return_value=True), \
             patch(f'{PREFIX}._collect_irqs', return_value={5225}), \
             patch(f'{PREFIX}.os.path.exists', return_value=True), \
             patch(f'{PREFIX}.open', m, create=True):
            results = parse_sriov.affine_vf_irqs('0000:07:02.0', '23,87')
        self.assertEqual(results, {5225: True})
        m().write.assert_called_once_with('23,87')

    def test_affine_vf_irqs_skips_vfio(self):
        with patch(f'{PREFIX}._driver_of_pci',
                   return_value=parse_sriov.DRIVER_VFIO), \
             MockHelper(stdout=''):
            self.assertIsNone(
                parse_sriov.affine_vf_irqs('0000:07:02.2', '23,87'))

    def test_affine_vf_irqs_skips_unbound(self):
        with patch(f'{PREFIX}._driver_of_pci', return_value=None), \
             MockHelper(stdout=''):
            self.assertIsNone(
                parse_sriov.affine_vf_irqs('0000:07:02.9', '23,87'))

    def test_affine_vf_irqs_missing_device_returns_empty(self):
        with patch(f'{PREFIX}._driver_of_pci', return_value='iavf'), \
             patch(f'{PREFIX}.os.path.isdir', return_value=False), \
             MockHelper(stdout=''):
            self.assertEqual(
                parse_sriov.affine_vf_irqs('0000:07:02.0', '23,87'), {})


@requires_irq_affinity
class TestAffineListFunctions(unittest.TestCase):
    """affine_pfs / affine_vfs orchestration (inner helpers mocked)."""

    def test_affine_pfs_all_ok(self):
        with patch(f'{PREFIX}.affine_pci_irqs',
                   return_value={1: True, 2: True}) as mock_aff, \
             MockHelper(stdout=''):
            ok = parse_sriov.affine_pfs(
                [{'pf_addr': '0000:07:00.0', 'cpu_list': '23,87'}])
        self.assertTrue(ok)
        mock_aff.assert_called_once_with('0000:07:00.0', '23,87')

    def test_affine_pfs_missing_cpu_list_warns_not_fail(self):
        with patch(f'{PREFIX}.affine_pci_irqs') as mock_aff, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov.affine_pfs(
                [{'pf_addr': '0000:07:00.0', 'cpu_list': None}])
        self.assertTrue(ok)
        mock_aff.assert_not_called()
        self.assertIn('no application_cpu_list', mock_helper.get_output_str())

    def test_affine_pfs_missing_pci_device_fails(self):
        with patch(f'{PREFIX}.affine_pci_irqs',
                   side_effect=FileNotFoundError('nope')), \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov.affine_pfs(
                [{'pf_addr': '0000:99:00.0', 'cpu_list': '23,87'}])
        self.assertFalse(ok)
        self.assertIn('ERROR', mock_helper.get_output_str())

    def test_affine_pfs_write_failure_fails(self):
        with patch(f'{PREFIX}.affine_pci_irqs',
                   return_value={1: 'failed: denied'}), \
             MockHelper(stdout=''):
            ok = parse_sriov.affine_pfs(
                [{'pf_addr': '0000:07:00.0', 'cpu_list': '23,87'}])
        self.assertFalse(ok)

    def test_affine_vfs_all_ok(self):
        with patch(f'{PREFIX}.affine_vf_irqs',
                   return_value={2: True}) as mock_aff, \
             MockHelper(stdout=''):
            ok = parse_sriov.affine_vfs(
                [{'vf_addr': '0000:07:02.0', 'cpu_list': '23,87'}])
        self.assertTrue(ok)
        mock_aff.assert_called_once_with('0000:07:02.0', '23,87')

    def test_affine_vfs_skipped_vf_not_failure(self):
        # affine_vf_irqs returns None for a skipped (vfio/unbound) VF.
        with patch(f'{PREFIX}.affine_vf_irqs', return_value=None), \
             MockHelper(stdout=''):
            ok = parse_sriov.affine_vfs(
                [{'vf_addr': '0000:07:02.2', 'cpu_list': '23,87'}])
        self.assertTrue(ok)

    def test_affine_vfs_missing_cpu_list_warns_not_fail(self):
        with patch(f'{PREFIX}.affine_vf_irqs') as mock_aff, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov.affine_vfs(
                [{'vf_addr': '0000:07:02.0', 'cpu_list': None}])
        self.assertTrue(ok)
        mock_aff.assert_not_called()
        self.assertIn('no application_cpu_list', mock_helper.get_output_str())

    def test_affine_vfs_write_failure_fails(self):
        with patch(f'{PREFIX}.affine_vf_irqs',
                   return_value={2: 'failed: denied'}), \
             MockHelper(stdout=''):
            ok = parse_sriov.affine_vfs(
                [{'vf_addr': '0000:07:02.0', 'cpu_list': '23,87'}])
        self.assertFalse(ok)


@requires_irq_affinity
class TestKernelIrqAffinityFallback(unittest.TestCase):
    """
    Fallback to the kernel irqaffinity cpulist when the hieradata has no
    'application_cpu_list' (e.g. first boot after an upgrade).
    """

    CMDLINE = ('BOOT_IMAGE=/vmlinuz root=/dev/mapper/cgts--vg-root--lv '
               'kthread_cpus=0,64 irqaffinity=23,87 '
               'isolcpus=nohz,domain,managed_irq_strict,1-22,24-63\n')

    @staticmethod
    def _kernel_irqaffinity(cmdline):
        with patch(f'{PREFIX}.open', mock_open(read_data=cmdline),
                   create=True):
            return parse_sriov._get_kernel_irqaffinity()

    def test_kernel_irqaffinity_parsed(self):
        self.assertEqual(self._kernel_irqaffinity(self.CMDLINE), '23,87')

    def test_kernel_irqaffinity_range(self):
        self.assertEqual(
            self._kernel_irqaffinity('quiet irqaffinity=2-15,34-47'),
            '2-15,34-47')

    def test_kernel_irqaffinity_absent(self):
        self.assertIsNone(
            self._kernel_irqaffinity('BOOT_IMAGE=/vmlinuz quiet\n'))

    def test_kernel_irqaffinity_ignores_other_keys(self):
        self.assertIsNone(
            self._kernel_irqaffinity('foo_irqaffinity=1-3 quiet'))

    def test_kernel_irqaffinity_read_error(self):
        with patch(f'{PREFIX}.open', side_effect=OSError('denied'),
                   create=True), \
             MockHelper(stdout='') as mock_helper:
            self.assertIsNone(parse_sriov._get_kernel_irqaffinity())
        self.assertIn('WARNING', mock_helper.get_output_str())

    def test_fill_only_missing_entries(self):
        pfs = [{'pf_addr': '0000:07:00.0', 'cpu_list': None},
               {'pf_addr': '0000:07:00.1', 'cpu_list': '5,6'}]
        vfs = [{'vf_addr': '0000:07:02.0', 'cpu_list': None}]
        with patch(f'{PREFIX}._get_kernel_irqaffinity',
                   return_value='23,87'), \
             MockHelper(stdout='') as mock_helper:
            parse_sriov._fill_missing_cpu_lists(pfs, vfs)
        self.assertEqual([p['cpu_list'] for p in pfs], ['23,87', '5,6'])
        self.assertEqual(vfs[0]['cpu_list'], '23,87')
        self.assertIn('irqaffinity=23,87', mock_helper.get_output_str())

    def test_fill_does_not_read_cmdline_when_nothing_missing(self):
        pfs = [{'pf_addr': '0000:07:00.0', 'cpu_list': '23,87'}]
        with patch(f'{PREFIX}._get_kernel_irqaffinity') as mock_kernel:
            parse_sriov._fill_missing_cpu_lists(pfs, [])
        mock_kernel.assert_not_called()
        self.assertEqual(pfs[0]['cpu_list'], '23,87')

    def test_fill_leaves_entries_when_no_irqaffinity(self):
        pfs = [{'pf_addr': '0000:07:00.0', 'cpu_list': None}]
        with patch(f'{PREFIX}._get_kernel_irqaffinity', return_value=None):
            parse_sriov._fill_missing_cpu_lists(pfs, [])
        self.assertIsNone(pfs[0]['cpu_list'])

    def test_apply_uses_irqaffinity_when_hieradata_has_no_cpu_list(self):
        """
        End to end through _apply_sriov_entries: PF and VF IRQs are
        affined to the kernel irqaffinity CPUs.
        """
        sriov_configs = {'sriov0': {'addr': '0000:07:00.0',
                                    'port_name': 'enp0s3'}}
        vf_affinity_list = [{'vf_addr': '0000:07:02.0', 'cpu_list': None}]
        with patch(f'{PREFIX}._get_kernel_irqaffinity',
                   return_value='23,87'), \
             patch(f'{PREFIX}.affine_pci_irqs',
                   return_value={1: True}) as mock_pf, \
             patch(f'{PREFIX}.affine_vf_irqs',
                   return_value={2: True}) as mock_vf, \
             MockHelper(stdout='') as mock_helper:
            ok = parse_sriov._apply_sriov_entries(
                sriov_configs, {}, [], [], vf_affinity_list)
        self.assertTrue(ok)
        mock_pf.assert_called_once_with('0000:07:00.0', '23,87')
        mock_vf.assert_called_once_with('0000:07:02.0', '23,87')
        self.assertNotIn('no application_cpu_list',
                         mock_helper.get_output_str())


if __name__ == '__main__':
    unittest.main()
