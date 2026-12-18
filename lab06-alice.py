#!/usr/bin/env python3
"""lab06-alice: spielt in Labor 06 die Administratorin alice.

alice meldet sich jede Minute per Telnet als "wartung" auf victim an und prueft
den Plattenplatz. Telnet ueberträgt alles im Klartext, auch das Passwort.

  sudo python3 lab06-alice.py start <IP-von-victim>   Konto anlegen, Wartung starten
  sudo python3 lab06-alice.py status                  Zeigt, ob die Wartung laeuft
  sudo python3 lab06-alice.py stop                    Wartung beenden

Das Passwort steht nur in /etc/lab06/alice.conf (nur fuer root lesbar). Wer es
dort nachliest, hat die Aufgabe nicht geloest.
"""
import json, os, re, secrets, subprocess, sys, time, warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
import telnetlib  # noqa: E402  (Python 3.10 auf alice)

CONF_DIR = "/etc/lab06"
CONF = CONF_DIR + "/alice.conf"
SELF = "/usr/local/sbin/lab06-alice"
UNIT = "/etc/systemd/system/lab06-wartung"
ADMIN_USER, ADMIN_PW = "msfadmin", "msfadmin"  # Standardkonto von Metasploitable2
USER = "wartung"
PROMPT = b"$ "


def login(host, user, pw, timeout=60):
    t = telnetlib.Telnet(host, 23, timeout)
    t.read_until(b"login: ", timeout)
    t.write(user.encode() + b"\n")
    t.read_until(b"Password: ", timeout)
    t.write(pw.encode() + b"\n")
    idx, _, text = t.expect([re.escape(PROMPT), b"Login incorrect"], timeout)
    if idx != 0:
        t.close()
        raise RuntimeError("Anmeldung als %s auf %s fehlgeschlagen" % (user, host))
    return t


def run(t, cmd, timeout=30):
    t.write(cmd.encode() + b"\n")
    return t.read_until(PROMPT, timeout).decode(errors="replace")


def start(host):
    if os.geteuid() != 0:
        sys.exit("Bitte mit sudo starten.")
    pw = secrets.token_urlsafe(9)
    flag = "LAB06{" + secrets.token_hex(6) + "}"
    t = login(host, ADMIN_USER, ADMIN_PW)
    sudo = "echo %s | sudo -S -p '' " % ADMIN_PW
    run(t, sudo + "true")
    run(t, sudo + "sh -c 'id %s >/dev/null 2>&1 || useradd -m -s /bin/bash %s'" % (USER, USER))
    run(t, sudo + "sh -c 'echo %s:%s | chpasswd'" % (USER, pw))
    run(t, sudo + "sh -c 'echo %s > /home/%s/flagge.txt; chown %s:%s /home/%s/flagge.txt; chmod 600 /home/%s/flagge.txt'"
        % (flag, USER, USER, USER, USER, USER))
    t.write(b"exit\n")
    t.close()
    login(host, USER, pw).close()  # Probe: neues Konto funktioniert

    os.makedirs(CONF_DIR, mode=0o700, exist_ok=True)
    with open(CONF, "w") as f:
        json.dump({"host": host, "user": USER, "password": pw}, f)
    os.chmod(CONF, 0o600)
    with open(__file__) as src, open(SELF, "w") as dst:
        dst.write(src.read())
    os.chmod(SELF, 0o755)
    with open(UNIT + ".service", "w") as f:
        f.write("[Unit]\nDescription=Labor 06: alice prueft victim per Telnet\n"
                "[Service]\nType=oneshot\nExecStart=/usr/bin/python3 %s check\n" % SELF)
    with open(UNIT + ".timer", "w") as f:
        f.write("[Unit]\nDescription=Labor 06: Wartung jede Minute\n"
                "[Timer]\nOnBootSec=30s\nOnUnitActiveSec=60s\nAccuracySec=1s\n"
                "[Install]\nWantedBy=timers.target\n")
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "enable", "--now", "lab06-wartung.timer"], check=True)
    print("alice meldet sich ab jetzt jede Minute per Telnet als '%s' auf %s an." % (USER, host))


def check():
    with open(CONF) as f:
        c = json.load(f)
    t = login(c["host"], c["user"], c["password"])
    run(t, "uptime")
    run(t, "df -h /")
    t.write(b"exit\n")
    t.close()


def status():
    r = subprocess.run(["systemctl", "is-active", "lab06-wartung.timer"], capture_output=True, text=True)
    print("Wartung:", r.stdout.strip() or "unbekannt")
    subprocess.run(["systemctl", "list-timers", "lab06-wartung.timer", "--no-pager"])


def stop():
    subprocess.run(["systemctl", "disable", "--now", "lab06-wartung.timer"])
    print("Wartung beendet.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "start":
        start(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] in ("check", "status", "stop"):
        {"check": check, "status": status, "stop": stop}[sys.argv[1]]()
    else:
        sys.exit(__doc__)
