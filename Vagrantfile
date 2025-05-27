# -*- mode: ruby -*-
# vi: set ft=ruby :

Vagrant.configure("2") do |config|
  config.vm.synced_folder '.', '/vagrant', disabled: true
  config.vm.define "ub1404" do |ub1404|
    ub1404.vm.box = "rapid7/metasploitable3-ub1404"
    ub1404.vm.hostname = "metasploitable3-ub1404"
    ub1404.ssh.username = 'vagrant'
    ub1404.ssh.password = 'vagrant'

    ub1404.vm.network "private_network", ip: '192.168.56.42', virtualbox__intnet: "internal"

    ub1404.vm.provider "virtualbox" do |v|
      v.name = "Metasploitable3-ub1404"
      v.memory = 2048
    end
  end

  config.vm.define "eve" do |eve|
    eve.vm.box = "kalilinux/rolling"
    eve.vm.hostname = "eve"
    eve.vm.network "private_network", ip: "192.168.56.41", virtualbox__intnet: "internal"
    eve.vm.provider "virtualbox" do |vb|
      vb.gui = false
    end
    
    # Copy the IP check script
    eve.vm.provision "file", source: "check_ip.sh", destination: "/tmp/check_ip.sh"
    
    # Set up the IP check script and cron job
    eve.vm.provision "shell", inline: <<-SHELL
      # Make the script executable and move to /usr/local/bin
      chmod +x /tmp/check_ip.sh
      mv /tmp/check_ip.sh /usr/local/bin/check_ip.sh
      
      # Set up cron job to run the script every minute
      echo "* * * * * root /usr/local/bin/check_ip.sh >> /var/log/ip_check.log 2>&1" > /etc/cron.d/ip_check
      
      # Set up a systemd timer to run the script every second (since cron's minimum interval is 1 minute)
      cat > /etc/systemd/system/ip-check.service <<EOF
[Unit]
Description=Check and set IP address for eth1
After=network.target

[Service]
Type=oneshot
ExecStart=/usr/local/bin/check_ip.sh
EOF

      cat > /etc/systemd/system/ip-check.timer <<EOF
[Unit]
Description=Run IP check every second

[Timer]
OnBootSec=10
OnUnitActiveSec=1s
AccuracySec=100ms

[Install]
WantedBy=timers.target
EOF

      # Enable and start the timer
      systemctl daemon-reload
      systemctl enable ip-check.timer
      systemctl start ip-check.timer
      
      echo "IP check script installed and configured to run every second"
    SHELL
  end

end
