class platform::memcached::params(
  $package_ensure = 'present',
  $logfile = '/var/log/memcached.log',
  # set CACHESIZE in /etc/sysconfig/memcached
  $max_memory_large = undef,
  $max_memory_small = undef,
  $tcp_port = 11211,
  $udp_port = 11211,
  # set MAXCONN in /etc/sysconfig/memcached
  $max_connections = 8192,
  $service_restart = true,
) {
  include ::platform::params
  $controller_0_hostname = $platform::params::controller_0_hostname
  $controller_1_hostname = $platform::params::controller_1_hostname
  $system_mode           = $platform::params::system_mode
  $system_type           = $platform::params::system_type

  if $system_type == 'All-in-one' and
    $platform::params::distributed_cloud_role != 'systemcontroller' {
    $processorcount = $platform::params::eng_workers
  } else {
    $processorcount = $facts['processors']['count']
  }

  if $system_mode == 'simplex' {
    $listen = $controller_0_hostname
  } else {
    case $facts['networking']['hostname'] {
      $controller_0_hostname: {
        $listen = $controller_0_hostname
      }
      $controller_1_hostname: {
        $listen = $controller_1_hostname
      }
      default: {
        # Multiplex: controller-2+ listen on their own hostname.
        $listen = $facts['networking']['hostname']
      }
    }
  }
}


class platform::memcached
  inherits ::platform::memcached::params {

  if $platform::params::distributed_cloud_role !='systemcontroller' {
    $local_max_memory = $max_memory_small
  } else {
    $local_max_memory = $max_memory_large
  }

  Anchor['platform::networking']

  -> class { '::memcached':
    package_ensure  => $package_ensure,
    logfile         => $logfile,
    listen          => $listen,
    tcp_port        => $tcp_port,
    udp_port        => $udp_port,
    max_connections => $max_connections,
    max_memory      => $local_max_memory,
    service_restart => $service_restart,
    processorcount  => $processorcount
  }

  -> exec { 'systemctl enable memcached.service':
    command => '/usr/bin/systemctl enable memcached.service',
  }
}

class platform::memcached::runtime {
  exec { 'systemctl restart memcached.service':
    command => '/usr/bin/systemctl restart memcached.service',
  }
}