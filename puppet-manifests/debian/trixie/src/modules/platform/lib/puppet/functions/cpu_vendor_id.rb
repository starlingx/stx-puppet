# Returns the CPU vendor identifier as reported by the kernel, for example
# "GenuineIntel" or "AuthenticAMD".
#
# This reads the 'vendor_id' field of /proc/cpuinfo, which is the same source
# the installer uses when it decides between the vendor specific IOMMU and
# pstate kernel parameters. Keying off 'vendor_id' rather than the model name
# keeps the manifests and the kickstart scripts in agreement.
#
# Implemented as a Puppet function (not a custom Facter fact) so that
# /proc/cpuinfo is only read when a manifest actually needs the value (i.e.
# when platform::compute::grub::params is compiled), rather than eagerly on
# every puppet apply during Facter fact gathering.
#
# Returns an empty string if the field cannot be read.
Puppet::Functions.create_function(:cpu_vendor_id) do
  dispatch :detect do
    return_type 'String'
  end

  def detect
    File.foreach('/proc/cpuinfo') do |line|
      next unless line.start_with?('vendor_id')

      return line.split(':', 2).last.to_s.strip
    end
    ''
  rescue StandardError
    ''
  end
end
