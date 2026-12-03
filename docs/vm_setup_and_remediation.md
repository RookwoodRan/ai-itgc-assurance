# VM setup, first run, remediation and retest

Only scan a machine you own. Any small Ubuntu 24.04 LTS VM works: a free-tier cloud instance (AWS EC2 t2.micro/t3.micro, Oracle Cloud Always Free, GCP e2-micro) or a local VM (Multipass, VirtualBox, UTM).

## 1. Prepare the VM

```bash
sudo apt-get update
sudo apt-get install -y git python3 python3-openpyxl lynis openssh-server
git clone https://github.com/RookwoodRan/ai-itgc-assurance.git
cd ai-itgc-assurance
```

Lynis from the Ubuntu archive can lag behind upstream. That is fine for this test; note the version in the README. For a current build, use the CISOfy repository or `git clone https://github.com/CISOfy/lynis` and put it on PATH.

## 2. Baseline run (expect failures)

```bash
sudo ./automation/run_all.sh
```

A stock Ubuntu image usually fails ITGC-AC-04 (for example `PermitRootLogin without-password`, `MaxAuthTries 6`, `X11Forwarding yes`, `PASS_MAX_DAYS 99999`) and, unless freshly patched, ITGC-PM-01. Each failure opens a finding in the workbook automatically. **Commit this run as-is.** The baseline failure is evidence; do not delete it.

```bash
git add evidence/automated workbook
git commit -m "Baseline automated ITGC run"
```

## 3. Remediate

> Keep an SSH session open while changing sshd settings, and confirm you can log in with your key before closing it. Do not lock yourself out.

```bash
# ITGC-AC-04: SSH hardening via a drop-in (keeps the vendor file untouched)
sudo tee /etc/ssh/sshd_config.d/60-itgc-hardening.conf >/dev/null <<'EOF'
PermitRootLogin no
PermitEmptyPasswords no
MaxAuthTries 4
LoginGraceTime 60
X11Forwarding no
IgnoreRhosts yes
HostbasedAuthentication no
LogLevel VERBOSE
ClientAliveInterval 300
ClientAliveCountMax 3
EOF
sudo chmod 600 /etc/ssh/sshd_config
sudo sshd -t && sudo systemctl reload ssh

# ITGC-AC-04: password aging defaults for new accounts
sudo sed -i 's/^PASS_MAX_DAYS.*/PASS_MAX_DAYS\t365/; s/^PASS_MIN_DAYS.*/PASS_MIN_DAYS\t1/' /etc/login.defs
# login.defs only affects accounts created afterwards; for existing human users:
#   sudo chage --maxdays 365 --mindays 1 <user>

# ITGC-PM-01: apply security updates
sudo apt-get update && sudo apt-get -y upgrade
# reboot if /var/run/reboot-required exists
```

Ubuntu's sshd uses the first value it reads, and `/etc/ssh/sshd_config.d/*.conf` is included near the top of sshd_config. If a cloud-init drop-in (for example `50-cloud-init.conf`) sets the same option, the lower-numbered file wins; check with `sudo sshd -T | grep -i <option>`.

## 4. Retest

```bash
sudo ./automation/run_all.sh
git add evidence/automated workbook
git commit -m "Retest after remediation"
```

A passing run records the retest date and result on the open finding. Closing it stays a human decision: open the Findings Log, review, and set Status to Closed. Leave at least one finding open (the planted ITGC-AC-02 exception covers this).
