class platform::exports {

  include ::platform::params

  # controller_config on each controller mounts the active controller's
  # /etc/platform read-write at boot. On multiplex any controller can be
  # that client, so the export names the controller hostnames: sysinv
  # reserves controller-<n> for controllers, so a worker or storage host
  # never matches.
  if $::platform::params::system_mode == 'multiplex' {
    $nfs_clients = 'controller-*'
  } elsif $::platform::params::system_mode == 'simplex' {
    $nfs_clients = undef
  } else {
    $nfs_clients = $::platform::params::mate_hostname
  }

  $exports_line = $nfs_clients ? {
    undef   => '',
    default => "/etc/platform\t\t ${nfs_clients}(no_root_squash,no_subtree_check,rw)",
  }

  file { '/etc/exports':
    ensure => present,
    mode   => '0600',
    owner  => 'root',
    group  => 'root',
  }
  -> file_line { '/etc/exports /etc/platform':
    path  => '/etc/exports',
    line  => $exports_line,
    match => '^/etc/platform\s',
  }
  -> exec { 'Re-export filesystems':
    command => 'exportfs -r',
  }
}
