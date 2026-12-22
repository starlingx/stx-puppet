
class platform::network::pxeboot::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::pxeboot::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::pxeboot::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = undef,
) { }

class platform::network::mgmt::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::mgmt::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::mgmt::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
  # network type specific parameters
  # TODO: remove platform_nfs_address when StarlingX rel 6 and 7 are not being used anymore
  $platform_nfs_address = undef,
  $fqdn_ready = undef,
) { }

class platform::network::oam::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::oam::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::oam::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
) { }

class platform::network::cluster_host::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::cluster_host::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::cluster_host::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
) { }

class platform::network::cluster_pod::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::cluster_pod::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::cluster_pod::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
) { }

class platform::network::cluster_service::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::cluster_service::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::cluster_service::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
) { }

class platform::network::ironic::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::ironic::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::ironic::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
) { }

class platform::network::admin::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::admin::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::admin::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
  # network type specific parameters
) { }

class platform::network::multicast::ipv4::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_address = undef,
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::multicast::ipv6::params(
  # shared parameters with base class - required for auto hiera parameter lookup
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
) { }

class platform::network::multicast::params(
  # this class contains the primary pool (ipv4 or ipv6) addresses for compatibility
  # shared parameters with base class - required for auto hiera parameter lookup
  $interface_name = undef,
  $interface_address = undef,
  $interface_devices = [],
  $subnet_version = undef,
  $subnet_network = undef,
  $subnet_network_url = undef,
  $subnet_prefixlen = undef,
  $subnet_netmask = undef,
  $subnet_start = undef,
  $subnet_end = undef,
  $gateway_address = undef,
  $controller_address = undef,  # controller floating
  $controller_address_url = undef,  # controller floating url address
  $controller0_address = undef, # controller unit0
  $controller1_address = undef, # controller unit1
  $controller_unit_addresses = {}, # multiplex: controller index -> unit addr
  $mtu = 1500,
  # network type specific parameters
  # TODO: remove platform_nfs_address when StarlingX rel 6 and 7 are not being used anymore
  $platform_nfs_address = undef,
  $fqdn_ready = undef,
) { }

define platform::network::network_address (
  $addresses,
  $ifname,
) {
  # In AIO simplex configurations, the management addresses are assigned to the
  # loopback interface. These addresses must be assigned using the host scope
  # or assignment is prevented (can't have multiple global scope addresses on
  # the loopback interface).

  $addresses.each |$address| {
    # For ipv6 the only way to initiate outgoing connections
    # over the fixed ips is to set preferred_lft to 0 for the
    # floating ips so that they are not used
    if $ifname == 'lo' {
      $options = 'scope host'
      $protocol = ''
    } elsif $address =~ Stdlib::IP::Address::V6 {
      $options = 'preferred_lft 0'
      $protocol = 'ipv6'
    } else {
      $options = ''
      $protocol = 'ipv4'
    }

    # Remove the subnet prefix if present ( e.g: 1.1.1.1/24 fd001::1/64)
    $ip_address = $address ? {
      /.+\// => $address.split('/')[0], # If there's a '/', take the part before it
      default => $address,              # Otherwise, keep it as is
    }

    # save subnet prefix if present ( e.g: 1.1.1.1/24 fd001::1/64)
    $ip_prefix = $address ? {
      /.+\// => $address.split('/')[1], # If there's a '/', take the part after it
      default => '',
    }

    # addresses should only be configured if running in simplex, otherwise SM
    # will configure them on the active controller.
    # Force a gratuitous ARP for IPv4 floating IPs, for fresh installs the
    # controller-0 works like simplex even for aio-dx/standard modes.
    exec { "Configuring ${name} IP address to ${address}":
      command   => "ip addr replace ${address} dev ${ifname} ${options}",
      logoutput => true,
      onlyif    => ['test -f /etc/platform/simplex',
                    'test ! -f /var/run/.network_upgrade_bootstrap'],
    }
    -> exec { "Send Gratuitous ARP for IPv4: ${ip_address}/${ip_prefix} on interface: ${name},${ifname}":
      command   => "arping -c 3 -U -I ${ifname} ${ip_address}",
      logoutput => 'on_failure',
      onlyif    => ["test ${ifname} != 'lo'",
                    "echo ${ip_address} | grep -qE '^([0-9]{1,3}\\.){3}[0-9]{1,3}$'",
                    'test -f /etc/platform/simplex',
                    'test ! -f /var/run/.network_upgrade_bootstrap'],
    }
    -> exec { "Send Unsolicited Advertisement for IPv6: ${ip_address}/${ip_prefix} on interface: ${name},${ifname}":
      command   => "/usr/libexec/heartbeat/send_ua ${ip_address} ${ip_prefix} ${ifname}",
      logoutput => 'on_failure',
      onlyif    => ["test ${ifname} != 'lo'",
                    "test ${ip_prefix} != ''",
                    "test ${protocol} == 'ipv6'",
                    'test -x /usr/libexec/heartbeat/send_ua',
                    'test -f /etc/platform/simplex',
                    'test ! -f /var/run/.network_upgrade_bootstrap'],
    }
  }
}


class platform::network::addresses (
  $address_config = {},
) {
  create_resources('platform::network::network_address', $address_config, {})
}


class platform::network::upgrade_fqdn_cleanup {
    # Remove this flag after the upgrade complete/abort
    # during the upgrade the controller-0 runs version X
    # and controller-1 runs version X+1
    # to use the FQDN the active controller must run dnsmasq
    # with the FQDN entries. It doesn't happen during an upgrade
    file {'/etc/platform/.upgrade_do_not_use_fqdn':
      ensure => absent,
    }
}

# TODO(fcorream): update_platform_nfs_ip_references is just necessary to allow
# an upgrade from StarlingX releases 6 or 7 to new releases.
# remove this class when StarlingX rel. 6 or 7 are not being used anymore
class platform::network::update_platform_nfs_ip_references (
) {
  include ::platform::network::mgmt::params
  include ::platform::upgrade::params

  $upgrade_to_release = $platform::upgrade::params::to_release
  $plat_nfs_ip = $platform::network::mgmt::params::platform_nfs_address
  $plat_nfs_prefixlen = $platform::network::mgmt::params::subnet_prefixlen
  $plat_nfs_iface = $platform::network::mgmt::params::interface_name

  # if plat_nfs_ip is empty, it means upgrade-activate was called again and there is nothing to do
  if $plat_nfs_ip and $plat_nfs_ip != '' {
    # platform-nfs-ip SM deprovision ( run in active and standby controller )
    exec {'Deprovision platform-nfs-ip (service-group-member platform-nfs-ip)':
      command => 'sm-deprovision service-group-member controller-services platform-nfs-ip --apply'
    }
    -> exec { 'Deprovision Platform-NFS IP service in SM (service platform-nfs-ip)':
      command => 'sm-deprovision service platform-nfs-ip',
    }
    -> exec { "Removing Plaform NFS IP address from interface: ${plat_nfs_iface}":
      command => "ip addr del ${plat_nfs_ip}/${plat_nfs_prefixlen} dev ${plat_nfs_iface}",
      onlyif  => "ip -br addr show dev ${plat_nfs_iface} 2>/dev/null | grep '${plat_nfs_ip}/${plat_nfs_prefixlen}' 1>/dev/null",
    }
    -> exec { "Removing Plaform NFS IP address from /${upgrade_to_release}/dnsmasq.hosts":
      command => "sed -i '/controller-platform-nfs/d' /opt/platform/config/${upgrade_to_release}/dnsmasq.hosts",
      onlyif  => "test -f /opt/platform/config/${upgrade_to_release}/dnsmasq.hosts",
    }
    -> exec { "Removing Plaform NFS IP address from /${upgrade_to_release}/hieradata/system.yaml":
      command => "sed -i '/platform_nfs_address/d' /opt/platform/puppet/${upgrade_to_release}/hieradata/system.yaml",
      onlyif  => "test -f /opt/platform/puppet/${upgrade_to_release}/hieradata/system.yaml",
    }
  } else {
    notice('update platform nfs ip not detected, deprovisioning skipped')
  }
}

class platform::network::routes (
  $route_config = {}
) {

  $routes_file = '/var/run/network-scripts.puppet/routes'
  $routes_dir = '/var/run/network-scripts.puppet/'
  $now = Timestamp()
  $formatted = $now.strftime('%Y-%m-%d %H:%M:%S %z')
  # Reset file /var/run/network-scripts.puppet/routes so that deleted routes don't persist
  exec { 'Erasing routes from file /var/run/network-scripts.puppet/routes':
    command => "/bin/sed -i '/# HEADER/!d' ${routes_file}",
    onlyif  => "test -f ${routes_file}",
  }
  -> file { $routes_dir:
    ensure => directory,
  }
  -> file { $routes_file:
    ensure  => file,
    content => template('platform/routes.erb'),
    owner   => 'root',
    group   => 'root',
    mode    => '0640',
  }
}

define platform::network::interfaces::rate_limit::tx_rate (
  Integer $max_tx_rate,
  String $address_pool,
  String $interface_name,
  Optional[Array[String]] $accept_subnet = undef,
  Enum['present', 'absent'] $ensure_rule = 'present',
) {

  $hashlimit_name = "${interface_name}-limit-${max_tx_rate}"

  # Convert max_tx_rate to Kilobytes/second
  # 1 Megabit (Mb) = 125 Kilobytes (KB)
  $max_tx_rate_kbps = $max_tx_rate * 125

  notify { "Configuring tx rate limit for ${interface_name}":
    message  => "Applying tx rate limit settings on ${interface_name}",
    loglevel => 'debug',
  }

  # Add IPv4 rules if needed
  if $address_pool == 'ipv4' or $address_pool == 'dual' {

    if $accept_subnet and !empty($accept_subnet) {
      platform::network::interfaces::accept::subnet { "${interface_name}-ipv4-egress":
        interface_name => $interface_name,
        address_pool   => 'ipv4',
        accept_subnet  => $accept_subnet,
        ensure_rule    => $ensure_rule,
        protocol       => 'IPv4',
        direction      => 'egress',
      }
    }

    firewall { "301 rate-limit egress IPv4 ${interface_name}":
      ensure          => $ensure_rule,
      chain           => 'OUTPUT',
      proto           => 'all',
      outiface        => $interface_name,
      jump            => 'drop',
      hashlimit_name  => "${hashlimit_name}-egress",
      hashlimit_above => "${max_tx_rate_kbps}kb/s",
      hashlimit_mode  => 'srcip',
      protocol        => 'IPv4',
    }
  }

  # Add IPv6 rules if needed
  if $address_pool == 'ipv6' or $address_pool == 'dual' {

    if $accept_subnet and !empty($accept_subnet) {
      platform::network::interfaces::accept::subnet { "${interface_name}-ipv6-egress":
        interface_name => $interface_name,
        address_pool   => 'ipv6',
        accept_subnet  => $accept_subnet,
        ensure_rule    => $ensure_rule,
        protocol       => 'IPv6',
        direction      => 'egress',
      }
    }

    firewall { "303 rate-limit egress IPv6 ${interface_name}":
      ensure          => $ensure_rule,
      chain           => 'OUTPUT',
      proto           => 'all',
      outiface        => $interface_name,
      jump            => 'drop',
      hashlimit_name  => "${hashlimit_name}-egress",
      hashlimit_above => "${max_tx_rate_kbps}kb/s",
      hashlimit_mode  => 'srcip',
      protocol        => 'IPv6',
    }
  }
}

define platform::network::interfaces::rate_limit::rx_rate (
  Integer $max_rx_rate,
  String $address_pool,
  String $interface_name,
  Optional[Array[String]] $accept_subnet = undef,
  Enum['present', 'absent'] $ensure_rule = 'present',
) {
  $hashlimit_name = "${interface_name}-limit-${max_rx_rate}"

  # Convert max_rx_rate to Kilobytes/second
  # 1 Megabit (Mb) = 125 Kilobytes (KB)
  $max_rx_rate_kbps = $max_rx_rate * 125

  notify { "Configuring rx rate limit for ${interface_name}":
    message  => "Applying rx rate limit settings on ${interface_name}",
    loglevel => 'debug',
  }

  # Add IPv4 rules if needed
  if $address_pool == 'ipv4' or $address_pool == 'dual' {

    if $accept_subnet and !empty($accept_subnet) {
      platform::network::interfaces::accept::subnet { "${interface_name}-ipv4-ingress":
        interface_name => $interface_name,
        address_pool   => 'ipv4',
        accept_subnet  => $accept_subnet,
        ensure_rule    => $ensure_rule,
        protocol       => 'IPv4',
        direction      => 'ingress',
      }
    }

    firewall { "300 rate-limit ingress IPv4 ${interface_name}":
      ensure          => $ensure_rule,
      chain           => 'INPUT',
      proto           => 'all',
      iniface         => $interface_name,
      jump            => 'drop',
      hashlimit_name  => "${hashlimit_name}-ingress",
      hashlimit_above => "${max_rx_rate_kbps}kb/s",
      hashlimit_mode  => 'dstip',
      protocol        => 'IPv4',
    }
  }

  # Add IPv6 rules if needed
  if $address_pool == 'ipv6' or $address_pool == 'dual' {

    if $accept_subnet and !empty($accept_subnet) {
      platform::network::interfaces::accept::subnet { "${interface_name}-ipv6-ingress":
        interface_name => $interface_name,
        address_pool   => 'ipv6',
        accept_subnet  => $accept_subnet,
        ensure_rule    => $ensure_rule,
        protocol       => 'IPv6',
        direction      => 'ingress',
      }
    }

    firewall { "302 rate-limit ingress IPv6 ${interface_name}":
      ensure          => $ensure_rule,
      chain           => 'INPUT',
      proto           => 'all',
      iniface         => $interface_name,
      jump            => 'drop',
      hashlimit_name  => "${hashlimit_name}-ingress",
      hashlimit_above => "${max_rx_rate_kbps}kb/s",
      hashlimit_mode  => 'dstip',
      protocol        => 'IPv6',
    }
  }
}

define platform::network::interfaces::rate_limit::interface (
  Optional[Integer] $max_tx_rate = undef,
  Optional[Integer] $max_rx_rate = undef,
  Optional[Enum['ipv4', 'ipv6', 'dual']] $address_pool = undef,
  Optional[Array[String]] $accept_subnet = undef,
) {

  $interface_name = $title

  if ($max_rx_rate != undef or $max_tx_rate != undef) {
    include platform::network::interfaces::rate_limit::load_driver
    if $personality == 'controller' {
        include platform::network::interfaces::rate_limit::bypass
    }
  } else {
    notice("No rate limiting configured for interface ${interface_name}")
  }

  if $max_tx_rate != undef and $max_tx_rate > 0 and $address_pool != undef {
    platform::network::interfaces::rate_limit::tx_rate { $interface_name:
      max_tx_rate    => $max_tx_rate,
      address_pool   => $address_pool,
      interface_name => $interface_name,
      accept_subnet  => $accept_subnet,
      ensure_rule    => 'present',
    }
  }
  elsif $max_tx_rate == 0 and $address_pool != undef {
    platform::network::interfaces::rate_limit::tx_rate { $interface_name:
      max_tx_rate    => 0,
      address_pool   => $address_pool,
      interface_name => $interface_name,
      accept_subnet  => $accept_subnet,
      ensure_rule    => 'absent',
    }
  }

  if $max_rx_rate != undef and $max_rx_rate > 0 and $address_pool != undef {
    platform::network::interfaces::rate_limit::rx_rate { $interface_name:
      max_rx_rate    => $max_rx_rate,
      address_pool   => $address_pool,
      interface_name => $interface_name,
      accept_subnet  => $accept_subnet,
      ensure_rule    => 'present',
    }
  }
  elsif $max_rx_rate == 0 and $address_pool != undef {
    platform::network::interfaces::rate_limit::rx_rate { $interface_name:
      max_rx_rate    => 0,
      address_pool   => $address_pool,
      interface_name => $interface_name,
      accept_subnet  => $accept_subnet,
      ensure_rule    => 'absent',
    }
  }
}

define platform::network::interfaces::accept::subnet (
  String $interface_name,
  String $address_pool,
  Enum['ingress', 'egress'] $direction,
  Enum['present', 'absent'] $ensure_rule = 'present',
  Enum['IPv4', 'IPv6'] $protocol = undef,
  Optional[Array[String]] $accept_subnet = undef,
) {
  if $accept_subnet and !empty($accept_subnet) {
    $accept_subnet.each |String $network_type| {

      $subnet = lookup(
        "platform::network::${network_type}::${address_pool}::params::subnet_network",
        { 'default_value' => undef }
      )
      $prefix = lookup(
        "platform::network::${network_type}::${address_pool}::params::subnet_prefixlen",
        { 'default_value' => undef }
      )

      if $subnet and $prefix {
        $cidr = "${subnet}/${prefix}"

        if $direction == 'ingress' {
          firewall { "100 accept ${network_type} ${direction} ${address_pool} ${interface_name}":
            ensure   => $ensure_rule,
            chain    => 'INPUT',
            proto    => 'all',
            source   => $cidr,
            iniface  => $interface_name,
            jump     => 'accept',
            protocol => $protocol,
          }
        } else {
          firewall { "101 accept ${network_type} ${direction} ${address_pool} ${interface_name}":
            ensure      => $ensure_rule,
            proto       => 'all',
            chain       => 'OUTPUT',
            destination => $cidr,
            outiface    => $interface_name,
            jump        => 'accept',
            protocol    => $protocol,
          }
        }
      } else {
        notice("Subnet or prefix not found for ${network_type} ${address_pool} ${interface_name}")
      }
    }
  }
}

class platform::network::interfaces::rate_limit::load_driver {
  # Load xt_hashlimit driver
  kmod::load { 'xt_hashlimit':
    ensure => 'present',
  }
}


class platform::network::interfaces::rate_limit::bypass {
  firewall { '200 accept ingress State Synchronization and heartbeat traffic (IPv4)':
    chain    => 'INPUT',
    proto    => 'udp',
    dport    => ['2222', '2223'],
    jump     => 'accept',
    protocol => 'IPv4',
  }

  firewall { '201 accept egress State Synchronization and heartbeat traffic (IPv4)':
    chain    => 'OUTPUT',
    proto    => 'udp',
    sport    => ['2222', '2223'],
    jump     => 'accept',
    protocol => 'IPv4',
  }

  # IPv6 Rules (ip6tables)
  firewall { '202 accept ingress State Synchronization and heartbeat traffic (IPv6)':
    chain    => 'INPUT',
    proto    => 'udp',
    dport    => ['2222', '2223'],
    jump     => 'accept',
    protocol => 'IPv6',
  }

  firewall { '203 accept egress State Synchronization and heartbeat traffic (IPv6)':
    chain    => 'OUTPUT',
    proto    => 'udp',
    sport    => ['2222', '2223'],
    jump     => 'accept',
    protocol => 'IPv6',
  }
}


class platform::network::interfaces::rate_limit (
  $rate_limit_config = {}
) {
  create_resources('platform::network::interfaces::rate_limit::interface', $rate_limit_config, {})
}


class platform::network::interfaces::rate_limit::runtime {
  include platform::network::interfaces::rate_limit
}


define platform::network::interfaces::sriov_ratelimit (
  $addr,
  $driver,
  $port_name,
  $vfnumber = undef,
  $max_tx_rate = undef
) {
  if $max_tx_rate {
    exec { "sriov-vf-rate-limit: ${title}":
      command   => template('platform/sriov.ratelimit.erb'),
      logoutput => true,
      tries     => 5,
      try_sleep => 1,
    }
  }
}


define platform::network::interfaces::channels::channel_config (
  Optional[Integer] $channels = undef,
  Optional[Integer] $sriov_vf_channels = undef,
) {
  if $channels {
    exec { "channels: ${title}":
      command   => "set_channels.sh ${title} ${channels}",
      path      => ['/usr/local/bin', '/usr/sbin', '/usr/bin', '/bin'],
      onlyif    => "/usr/sbin/ethtool -l ${title}",
      logoutput => true,
    }
  }
}


class platform::network::interfaces::channels::runtime {
  include platform::network::interfaces::channels
  # Changing PF channels re-requests the PF IRQs; re-run the SR-IOV config
  # to restore PF/VF IRQ affinity.
  include platform::network::interfaces::sriov::config
}

class platform::network::interfaces::channels (
    $channel_config = {}
) {
  create_resources('platform::network::interfaces::channels::channel_config', $channel_config, {})
}


class platform::network::interfaces::sriov (
  $sriov_config = {}
) {
}


class platform::network::interfaces::sriov::enable
  inherits platform::network::interfaces::sriov {

  Anchor['platform::networking'] -> Class[$name]

  Platform::Network::Interfaces::Channels::Channel_config <| |> -> Class[$name]

  $now       = Timestamp()
  $timestamp = $now.strftime('%Y_%m_%d_%H_%M_%S')
  $tempfile  = "/tmp/sriov_enable_${timestamp}.json"

  $sriov_cfg = {
    'platform::network::interfaces::sriov::sriov_config' => $sriov_config,
  }
  $json_cfg = $sriov_cfg.to_json

  file { $tempfile:
    ensure  => file,
    content => $json_cfg,
    mode    => '0644',
  }
  -> exec { 'Sriov_enable':
    command   => "parse_sriov.py enable ${tempfile}",
    path      => ['/usr/local/bin', '/usr/bin', '/bin'],
    logoutput => true,
  }
  ~> exec { "Delete ${tempfile} (enable)":
    command     => "rm -f ${tempfile}",
    path        => ['/bin', '/usr/bin'],
    refreshonly => true,
    logoutput   => true,
  }
}

class platform::network::interfaces::sriov::config
  inherits platform::network::interfaces::sriov {
  Anchor['platform::networking'] -> Class[$name]

  Platform::Network::Interfaces::Channels::Channel_config <| |> -> Class[$name]

  $now = Timestamp()
  $timestamp = $now.strftime('%Y_%m_%d_%H_%M_%S')
  $tempfile  = "/tmp/sriov_config_${timestamp}.json"
  $sriov_cfg = { 'platform::network::interfaces::sriov::sriov_config' => $sriov_config }
  $json_cfg  = $sriov_cfg.to_json

  file { $tempfile:
    ensure  => file,
    content => $json_cfg,
    mode    => '0644',
  }
  -> exec { 'Sriov_vf_bind':
    command   => "parse_sriov.py ${tempfile}",
    path      => ['/usr/local/bin', '/usr/bin', '/bin'],
    logoutput => true,
  }
  ~> exec { "Delete ${tempfile}":
    command     => "rm -f ${tempfile}",
    path        => ['/bin', '/usr/bin'],
    refreshonly => true,
    logoutput   => true,
  }
}

class platform::network::interfaces::sriov::runtime {
  include ::platform::network::interfaces::sriov::enable
}

class platform::network::interfaces::sriov::vf::runtime {
  include ::platform::network::interfaces::sriov::config
}

define platform::network::interfaces::fpga::n3000 (
  $device_id,
  $used_by
) {
  if ($device_id != undef) and ($device_id == '0d58') {
    include ::platform::devices::fpga::n3000::reset
    exec { "ifdown/up: ${title}":
      command   => template('platform/interface.ifup.erb'),
      logoutput => true,
      require   => Class['::platform::devices::fpga::n3000::reset'],
    }
    -> Class['::platform::network::interfaces::sriov::config']
  }
}

class platform::network::interfaces::fpga (
  $fpga_config = {}
) {
}

class platform::network::interfaces::fpga::config
  inherits platform::network::interfaces::fpga {
  Anchor['platform::networking'] -> Class[$name]
  create_resources('platform::network::interfaces::fpga::n3000', $fpga_config, {})
}


class platform::network::interfaces (
  $network_config = {},
) {
  create_resources('network_config', $network_config, {})
}

class platform::network::blackhole (
  $ipv4_host = undef,
  $ipv4_subnet = undef,
  $ipv6_host = undef,
  $ipv6_subnet = undef,
) {
}

class platform::network::apply {
  include ::platform::params
  include ::platform::network::interfaces
  include ::platform::network::addresses
  include ::platform::network::routes
  include ::platform::network::interfaces::rate_limit
  include ::platform::network::interfaces::channels
  include ::platform::network::blackhole

  Exec['cleanup-interfaces-file']
  -> Network_config <| |>
  -> Exec['apply-network-config']
  -> Exec['install-ipv4-blackhole-address-rule-simplex']
  -> Exec['remove-ipv4-blackhole-address-rule-duplex']
  -> Exec['install-ipv6-blackhole-address-rule-simplex']
  -> Exec['remove-ipv6-blackhole-address-rule-duplex']
  -> Platform::Network::Network_address <| |>
  -> Exec['wait-for-tentative']
  -> Anchor['platform::networking']

  exec {'apply-network-config':
    command => 'apply_network_config.py',
  }

  # Wait for network interface to leave tentative state during ipv6 DAD, if interface is UP
  exec { 'wait-for-tentative':
    path      => '/usr/bin:/usr/sbin:/bin:/usr/local/bin',
    command   => 'check_ipv6_tentative_addresses.py',
    logoutput => true,
    tries     => 10,
    try_sleep => 1,
    onlyif    => 'test ! -f /var/run/.network_upgrade_bootstrap',
  }

  exec { 'cleanup-interfaces-file':
    command   => 'rm -f /var/run/network-scripts.puppet/interfaces && touch /var/run/network-scripts.puppet/interfaces',
    logoutput => true,
    onlyif    => 'test -f /var/run/network-scripts.puppet/interfaces',
  }

  # The commands below are used for the DRBD peer in AIO-SX as it needs one address to be provided
  # not using a blackhole route because it triggers connection errors messages from the DRBD kernel modules
  # this rule will prevent these packets to reach the outside world
  # lint:ignore:140chars
  exec { 'install-ipv4-blackhole-address-rule-simplex':
    command   => "iptables -t raw -A OUTPUT -d ${::platform::network::blackhole::ipv4_host} -j DROP -m comment --comment 'stx drop rule for blackhole address in AIO-SX'",
    logoutput => true,
    unless    => "iptables -t raw -L OUTPUT | grep -q 'DROP.*${::platform::network::blackhole::ipv4_host}';",
    onlyif    => 'test -f /etc/platform/simplex',
  }

  exec { 'install-ipv6-blackhole-address-rule-simplex':
    command   => "ip6tables -t raw -A OUTPUT -d ${::platform::network::blackhole::ipv6_host} -j DROP  -m comment --comment 'stx drop rule for blackhole address in AIO-SX'",
    logoutput => true,
    unless    => "ip6tables -t raw -L OUTPUT | grep -q 'DROP.*${::platform::network::blackhole::ipv6_host}';",
    onlyif    => 'test -f /etc/platform/simplex',
  }

  exec { 'remove-ipv4-blackhole-address-rule-duplex':
    command   => "iptables -t raw -D OUTPUT \$(iptables -t raw -L OUTPUT -n --line-numbers | grep -E 'DROP.*${::platform::network::blackhole::ipv4_host}' | awk '{print \$1}')",
    logoutput => true,
    onlyif    => ["iptables -t raw -L OUTPUT | grep -q -E 'DROP.*${::platform::network::blackhole::ipv4_host}';", 'test ! -f /etc/platform/simplex'],
  }

  exec { 'remove-ipv6-blackhole-address-rule-duplex':
    command   => "ip6tables -t raw -D OUTPUT \$(ip6tables -t raw -L OUTPUT -n --line-numbers | grep -E 'DROP.*${::platform::network::blackhole::ipv6_host}' | awk '{print \$1}')",
    logoutput => true,
    onlyif    => ["ip6tables -t raw -L OUTPUT | grep -q -E 'DROP.*${::platform::network::blackhole::ipv6_host}';", 'test ! -f /etc/platform/simplex'],
  }
  # lint:endignore:140chars
}


class platform::network {
  include ::platform::params
  include ::platform::network::mgmt::params
  include ::platform::network::cluster_host::params

  include ::platform::network::apply

  $management_interface = $platform::network::mgmt::params::interface_name

  $testcmd = '/usr/local/bin/connectivity_test'

  if $personality != 'controller' {
    if $management_interface {
      exec { 'connectivity-test-management':
        command => "${testcmd} -t 70 -i ${management_interface} controller-platform-nfs; /bin/true",
        require => Anchor['platform::networking'],
        onlyif  => 'test ! -f /etc/platform/simplex',
      }
    }
  }
}


class platform::network::runtime {
  class {'::platform::network::apply':
    stage => pre
  }
}


class platform::network::routes::runtime {
  include ::platform::network::routes
  include ::platform::params
  $dc_role = $platform::params::distributed_cloud_role

  # in DC setups the firewall needs to be updated also in the controllers
  if ($dc_role == 'systemcontroller' and $personality == 'controller') {

    # systemcontroller for the management network
    include ::platform::firewall::mgmt::runtime

    Exec['apply-network-config route setup']
    -> Class['::platform::firewall::mgmt::runtime']

  } elsif ($dc_role == 'subcloud' and $personality == 'controller') {

    # subcloud for the management and admin networks
    include ::platform::firewall::mgmt::runtime
    include ::platform::firewall::admin::runtime

    Exec['apply-network-config route setup']
    -> Class['::platform::firewall::mgmt::runtime']
    -> Class['::platform::firewall::admin::runtime']

  } else {

    Exec['apply-network-config route setup']

  }

  exec {'apply-network-config route setup':
    command => 'apply_network_config.py --routes',
  }
}

class platform::network::upgrade_fqdn_cleanup::runtime {
  include platform::network::upgrade_fqdn_cleanup
}
