#
# SPDX-License-Identifier: Apache-2.0
#
# Copyright (C) 2019-2026 Intel Corporation
#

BINDIR ?= /usr/local/bin
CONFIGDIR ?= /etc/puppet
MODULEDIR ?= /usr/share/puppet/modules
PMONDIR ?= /usr/share/starlingx/pmon.d

install:
ifdef ignore_puppet_warnings
	install -m 755 -D bin/puppet-manifest-apply-ignore-warnings.sh $(BINDIR)/puppet-manifest-apply.sh
else
	install -m 755 -D bin/puppet-manifest-apply.sh $(BINDIR)/puppet-manifest-apply.sh
endif
	install -m 755 -D bin/apply_network_config.py $(BINDIR)/apply_network_config.py
	install -m 755 -D bin/k8s_wait_for_endpoints_health.py $(BINDIR)/k8s_wait_for_endpoints_health.py
	install -m 755 -D bin/kube-wait-control-plane-terminated.sh $(BINDIR)/kube-wait-control-plane-terminated.sh
	install -m 755 -D bin/puppet-update-grub-env.py $(BINDIR)/puppet-update-grub-env.py
	install -m 755 -D bin/remove_unused_calico_hostendpoints.sh $(BINDIR)/remove_unused_calico_hostendpoints.sh
	install -m 755 -D bin/remove_unused_calico_networksets.sh $(BINDIR)/remove_unused_calico_networksets.sh
	install -m 755 -D bin/calico_firewall_apply_hostendp.sh $(BINDIR)/calico_firewall_apply_hostendp.sh
	install -m 755 -D bin/calico_firewall_apply_policy.sh $(BINDIR)/calico_firewall_apply_policy.sh
	install -m 755 -D bin/calico_firewall_apply_networkset.sh $(BINDIR)/calico_firewall_apply_networkset.sh
	install -m 755 -D bin/kube-controlplane-endpoint.sh $(BINDIR)/kube-controlplane-endpoint.sh
	install -m 755 -D bin/kubelet-cleanup-orphaned-volumes.sh $(BINDIR)/kubelet-cleanup-orphaned-volumes.sh
	install -m 755 -D bin/etcd_duplex_migration.py $(BINDIR)/etcd_duplex_migration.py
	install -m 755 -D bin/check_ipv6_tentative_addresses.py $(BINDIR)/check_ipv6_tentative_addresses.py
	install -m 755 -D bin/etcd_cert_sans.py $(BINDIR)/etcd_cert_sans.py
	install -m 755 -D bin/manage_partitions_pre_script.sh $(BINDIR)/manage_partitions_pre_script.sh
	install -m 755 -D bin/dual-stack-kubelet.py $(BINDIR)/dual-stack-kubelet.py
	install -m 755 -D bin/dual-stack-kubeadm.py $(BINDIR)/dual-stack-kubeadm.py
	install -m 755 -D bin/dual-stack-kubeproxy.py $(BINDIR)/dual-stack-kubeproxy.py
	install -m 755 -D bin/dual-stack-calico.py $(BINDIR)/dual-stack-calico.py
	install -m 755 -D bin/dual-stack-multus.py $(BINDIR)/dual-stack-multus.py
	install -m 755 -D bin/verify-systemd-running.sh $(BINDIR)/verify-systemd-running.sh
	install -m 755 -D bin/parse_sriov.py $(BINDIR)/parse_sriov.py
	install -m 755 -D bin/set_channels.sh $(BINDIR)/set_channels.sh
	install -m 755 -D bin/ptp-instance-notify.sh $(BINDIR)/ptp-instance-notify.sh
	install -m 755 -D bin/reconcile_oidc_role_bindings.py $(BINDIR)/reconcile_oidc_role_bindings.py
	install -m 755 -D bin/configure_sriov_numvfs.py $(BINDIR)/configure_sriov_numvfs.py
	install -m 755 -D bin/etcd_fixed_membership.py $(BINDIR)/etcd_fixed_membership.py
	install -m 755 -D bin/ensure-etcd-floating-ip.sh $(BINDIR)/ensure-etcd-floating-ip.sh

	install -d -m 0755 $(CONFIGDIR)
	install -m 640 etc/hiera.yaml $(CONFIGDIR)
	cp -R hieradata $(CONFIGDIR)/
	cp -R manifests $(CONFIGDIR)/
	install -d -m 0755 $(MODULEDIR)
	cp -R modules/platform $(MODULEDIR)/
	cp -R modules/openstack $(MODULEDIR)/

	# strongswan pmon config - installed here so usm-initialize can symlink it
	install -d -m 0755 $(PMONDIR)
	install -m 644 usm/etc/pmon.d/strongswan.conf $(PMONDIR)/strongswan.conf
