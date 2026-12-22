class platform::smapi::params (
  $auth_username = undef,
  $keystone_auth_url = undef,
  $keystone_username = undef,
  $keystone_password = undef,
  $public_url = undef,
  $admin_url = undef,
  $bind_ip = undef,
  $port = undef,
  $region = undef,
) {}

class platform::smapi::haproxy
  inherits ::platform::smapi::params {

  include ::platform::params
  include ::platform::haproxy::params

  $system_mode = $platform::params::system_mode

  if $system_mode != 'simplex' {
    platform::haproxy::proxy { 'sm-api-internal':
      server_name        => 's-smapi-internal',
      public_ip_address  => $platform::haproxy::params::private_ip_address,
      public_port        => $port,
      public_api         => false,
      private_ip_address => $bind_ip,
      private_port       => $port,
    }
  }

  platform::haproxy::proxy { 'sm-api-public':
    server_name  => 's-smapi-public',
    public_port  => $port,
    private_port => $port,
  }

  # Configure rules for DC https enabled admin endpoint.
  if ($platform::params::distributed_cloud_role == 'systemcontroller' or
      $platform::params::distributed_cloud_role == 'subcloud') {
    platform::haproxy::proxy { 'sm-api-admin':
      https_ep_type     => 'admin',
      server_name       => 's-smapi-admin',
      public_ip_address => $platform::haproxy::params::private_ip_address,
      public_port       => $port + 1,
      private_port      => $port,
    }
  }
}

class platform::smapi::common
  inherits ::platform::smapi::params {
  if ($platform::params::init_keystone) {
      include ::smapi::keystone::auth
  }

  include ::platform::params
  $bind_host_name = $platform::params::hostname
  file { '/etc/sm-api/sm-api.conf':
    ensure  => 'present',
    content => template('platform/sm-api.conf.erb'),
    owner   => 'root',
    group   => 'root',
    mode    => '0400',
  }
}

# sm-api runs on the SM-managed pair only; see platform::sm::disabled.
class platform::smapi::disabled {
  # sm-api is packaged enabled, so returning early from platform::smapi
  # leaves systemd starting it anyway. With no services provisioned for
  # this host it fails to initialise its service table (NOT_FOUND) and
  # raises alarm 200.006, marking the controller degraded.
  # Masked, not only disabled: the package preset enables the unit, so
  # systemd queues its start at boot after config.service, and a start
  # queued before this stop runs once config.service finishes. A masked
  # unit is never started.
  service { 'sm-api':
    ensure => 'stopped',
    enable => mask,
  }
  # Take sm-api out of pmon before stopping it, as platform::sm::disabled
  # does for sm: otherwise pmon keeps monitoring the absent process and
  # hostwd declares the host failed, resetting it in a loop.
  exec { 'stop pmon monitoring of sm-api':
    command => '/usr/local/sbin/pmon-stop sm-api',
    onlyif  => '/usr/bin/test -f /etc/pmon.d/sm-api.conf',
  }
  -> file { '/etc/pmon.d/sm-api.conf':
    ensure => absent,
  }
  -> Service['sm-api']
  # Clear a failed state left by an earlier boot; a unit that is not
  # failed is left alone.
  exec { 'reset-failed sm-api':
    command => '/usr/bin/systemctl reset-failed sm-api.service',
    onlyif  => '/usr/bin/systemctl is-failed --quiet sm-api.service',
    require => Service['sm-api'],
  }
}

class platform::smapi {
  include ::platform::params
  unless $::platform::params::sm_managed_controller {
    include ::platform::smapi::disabled
    return()
  }
  include ::platform::smapi::common
  include ::platform::smapi::haproxy
}
