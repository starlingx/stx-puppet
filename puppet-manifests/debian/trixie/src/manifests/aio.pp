#
# puppet manifest for controller nodes of AIO system
#

Exec {
  timeout => 600,
  path => '/usr/bin:/usr/sbin:/bin:/sbin:/usr/local/bin:/usr/local/sbin'
}

class { '::firewall':
  ensure => stopped
}

include ::platform::config
include ::platform::config::iscsi
include ::platform::config::nvme
include ::platform::sysctl::controller
include ::platform::filesystem::opt_platform_local
include ::platform::filesystem::controller

# A non-SM controller has no DRBD mount over /opt/platform, so it gets a
# local directory. The file resources under /opt/platform are already
# ordered after it by autorequire, and nothing in
# platform::filesystem::controller uses it; this ordering is a safeguard
# that creates it early, for resources that write there without a File
# dependency.
Class['::platform::filesystem::opt_platform_local']
-> Class['::platform::filesystem::controller']
include ::platform::firewall::calico::controller
include ::platform::dhclient
include ::platform::partitions
include ::platform::lvm::aio
include ::platform::network

# DRBD and the services replicated between the SM-managed controller
# pair only run on controller-0 and controller-1. In multiplex mode,
# controller-2+ are kubernetes/haproxy peers without SM and must not
# configure them. Declared here (before their consumers) so ordering
# references guarded by defined() still bind on controller-0/1.
if $::platform::params::sm_managed_controller {
  include ::platform::drbd
  include ::platform::ldap::server
  include ::platform::amqp::rabbitmq
  include ::platform::postgresql::server
  include ::platform::dockerdistribution
}

# etcd is NOT SM-pair-only: on multiplex every controller runs a fixed etcd
# member of its own (fixed-N), so controller-2+ need this class too. The class
# itself selects a fixed-only path for them, with no DRBD and no floating
# instance. Without this they get no etcd-fixed unit, no /etc/default/etcd-fixed
# and no data directory, while the membership audit still registers a member for
# them - leaving the cluster permanently short of a voter.
include ::platform::etcd

include ::platform::exports
include ::platform::dns
include ::platform::password
include ::platform::ldap::client
include ::platform::sssd
include ::platform::customsh::config
include ::platform::faillock::config
include ::platform::users
include ::platform::ntp::server
include ::platform::ntp::client
include ::platform::ptpinstance
include ::platform::ptpinstance::nic_clock
include ::platform::ptpinstance::gnss_monitor
include ::platform::lldp
include ::platform::haproxy::server
include ::platform::grub
include ::platform::k8splatform
include ::platform::openbao
include ::platform::docker::controller
include ::platform::containerd::controller
include ::platform::kubernetes::gate
include ::platform::ejbca
include ::platform::helm
include ::platform::tty
include ::platform::coredump::k8s_token_handler::controller
include ::platform::crashdump

include ::platform::usm
include ::platform::usm::api

include ::platform::remotelogging
include ::platform::remotelogging::proxy

include ::platform::sysinv
include ::platform::sysinv::api
include ::platform::sysinv::conductor

include ::platform::mtce
include ::platform::mtce::agent

include ::platform::memcached

include ::platform::nfv
include ::platform::nfv::api

include ::platform::ceph::controller
include ::platform::ceph::rgw

include ::platform::collectd

include ::platform::fm
include ::platform::fm::api

include ::platform::multipath
include ::platform::client
include ::openstack::keystone
include ::openstack::keystone::api

include ::openstack::horizon

include ::platform::dcmanager
include ::platform::dcmanager::manager

include ::platform::dcorch
include ::platform::dcorch::engine
include ::platform::dcorch::api_proxy
include ::platform::dcmanager::api
include ::platform::certmon
include ::platform::certalarm

include ::platform::dcdbsync
include ::platform::dcdbsync::api

include ::platform::dcagent
include ::platform::dcagent::api

include ::openstack::barbican
include ::openstack::barbican::api

include ::platform::smapi
include ::platform::sm

include ::platform::lmon
include ::platform::rook
include ::platform::deviceimage

include ::platform::compute
include ::platform::vswitch
include ::platform::devices
include ::platform::network::interfaces::sriov::config
include ::platform::network::interfaces::fpga::config
include ::platform::worker::storage
include ::platform::kubernetes::aio
include ::platform::logpermission
include ::platform::stalld

class { '::platform::config::aio::post':
  stage => post,
}

if $facts['os']['family'] == 'Debian' {
  lookup('classes', {merge => unique}).include
} else {
  hiera_include('classes')
}
