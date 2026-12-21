#!/usr/bin/env bash
# Run from a fresh clone as root on the Arch Linux worker.
set -euo pipefail

fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $EUID == 0 && -e /etc/arch-release && -d /run/systemd/system ]] ||
    fail 'Executa como root na máquina Arch Linux com systemd.'
[[ $(uname -m) == x86_64 ]] && grep -qw bmi2 /proc/cpuinfo ||
    fail 'Esta compilação do Booot precisa de x86-64 com BMI2.'

threads=${1:-$(nproc)}
name=${2:-hetzner-r5-01}
username=${3:-boootadmin}
[[ $threads =~ ^[1-9][0-9]{0,2}$ ]] && ((threads <= $(nproc) && threads <= 256)) ||
    fail 'Número de threads inválido.'
[[ $name =~ ^[a-zA-Z0-9_.-]+$ && $username =~ ^[a-zA-Z0-9_.-]+$ ]] ||
    fail 'Nome da máquina ou da conta inválido.'

repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
state=/var/lib/booot-worker
conf=/etc/booot-worker
unit=/etc/systemd/system/booot-worker.service
[[ ! -e $unit && ! -e $state && ! -e $conf ]] ||
    fail 'Instalação existente. Consulta systemctl status booot-worker antes de continuar.'
for program in git tar python3 fpc gcc make runuser systemd-analyze; do
    command -v "$program" >/dev/null || fail "Falta instalar $program."
done
python3 -I -c 'import requests, cpuinfo, psutil'
systemd-analyze verify "$repo/Scripts/booot-worker.service"
printf 'Máquina %s | %s threads | conta %s | FPC %s\n' "$name" "$threads" "$username" "$(fpc -iV)"

# Check credentials without claiming a workload or putting the password in argv.
IFS= read -rs -p "Password de $username no OpenBench: " password </dev/tty
printf '\n'
[[ -n $password ]] || fail 'Password vazia.'
printf '%s' "$password" | python3 -I -c '
import requests, sys
try:
    response = requests.post("https://booot-bench.duckdns.org/clientVersionRef/",
        data={"username": sys.argv[1], "password": sys.stdin.read()},
        allow_redirects=False, timeout=30)
    response.raise_for_status()
    if "client_version" not in response.json():
        sys.exit("O OpenBench não aceitou a conta. Verifica a password e se a conta está ativa.")
except (requests.RequestException, ValueError):
    sys.exit("Sem resposta válida do OpenBench. Verifica a ligação e volta a tentar.")
' "$username"

if ! id booot-worker >/dev/null 2>&1; then
    useradd --system --user-group --home-dir "$state" --no-create-home --shell /usr/bin/nologin booot-worker
fi
[[ $(id -u booot-worker) != 0 && $(id -gn booot-worker) == booot-worker ]] ||
    fail 'Conta local booot-worker incompatível.'
install -d -m 0700 -o booot-worker -g booot-worker "$state"
# Export tracked code only. Never copy a different machine's machine.txt or caches.
git -C "$repo" archive HEAD Client | runuser -u booot-worker -- tar -xf - -C "$state"
cd "$state/Client"
runuser -u booot-worker -- test -x compat/legacy-booot/fpc
runuser -u booot-worker -- python3 -B -c 'import worker'
install -d -m 0700 "$conf"
umask 077
printf '%s' "$password" > "$conf/password"
unset password
printf 'OPENBENCH_USERNAME=%s\nWORKER_NAME=%s\nWORKER_THREADS=%s\n' \
    "$username" "$name" "$threads" > "$conf/worker.conf"
install -m 0644 "$repo/Scripts/booot-worker.service" "$unit"
systemctl daemon-reload
systemctl enable --now booot-worker.service
systemctl is-active booot-worker.service
printf 'Para acompanhar a ligação, usa journalctl -u booot-worker -f\n'
