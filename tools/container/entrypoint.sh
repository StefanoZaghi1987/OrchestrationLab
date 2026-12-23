#!/usr/bin/env bash
# Inside the container: get the project from a Git bundle, prepare it, close the network,
# and only then start the run as a user without rights. /in is read-only. Only root can open /out, and the host copies it.
set -euo pipefail
cd /

AGENT=(setpriv --reuid=agent --regid=agent --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs
  env HOME=/home/agent USER=agent "PATH=/home/agent/.local/bin:$PATH")
as_agent() { "${AGENT[@]}" "$@"; }
cannot_start() { echo "Cannot start: $1" >&2; exit 2; }

# Root never opens a file that the agent made: it only reads a pipe.
save() {
  local head
  head=$(as_agent git -C /work/project rev-parse HEAD) || return 0
  if [ "$head" != "${saved:-$START}" ]; then
    # HEAD too: a session can leave the branch. An earlier result stays if this one fails.
    if as_agent git -C /work/project bundle create -q - "$BRANCH" HEAD "^$START" | cat > /out/result.tmp; then
      mv /out/result.tmp /out/result.bundle
      saved=$head
    fi
  fi
  as_agent sh -c 'cat /work/project/.git/run_units/*.log 2>/dev/null' | cat > /out/run.log || true
}

as_agent git clone -q --branch "$BRANCH" /in/project.bundle /work/project || cannot_start "the project cannot be copied"
as_agent git -C /work/project remote remove origin
START=$(as_agent git -C /work/project rev-parse HEAD)
cd /work/project

if [ -n "${PREPARE:-}" ]; then
  echo "Preparing with an open network and without the login: $PREPARE"
  as_agent env -u CLAUDE_CODE_OAUTH_TOKEN -u ANTHROPIC_API_KEY bash -c "$PREPARE" || cannot_start "the preparation failed"
  [ -z "$(as_agent git status --porcelain)" ] || cannot_start "the preparation changes files that Git does not ignore"
fi

# The allowed names get a fixed address, and DNS is closed, because a DNS query can also carry data out.
rules=()
for name in $ALLOW; do
  addresses=$(getent ahostsv4 "$name" | awk '{print $1}' | sort -u)
  [ -n "$addresses" ] || cannot_start "no address for $name"
  for address in $addresses; do
    echo "$address $name" >> /etc/hosts
    rules+=("$address")
  done
done
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT DROP
iptables -A OUTPUT -d 127.0.0.11 -j REJECT # The DNS server of Docker networks.
iptables -A INPUT -i lo -j ACCEPT; iptables -A OUTPUT -o lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
for address in "${rules[@]}"; do iptables -A OUTPUT -p tcp -d "$address" --dport 443 -j ACCEPT; done
iptables -A OUTPUT -j REJECT
if [ -s /proc/net/if_inet6 ]; then
  ip6tables -P INPUT DROP && ip6tables -P OUTPUT DROP && ip6tables -A INPUT -i lo -j ACCEPT \
    && ip6tables -A OUTPUT -o lo -j ACCEPT || cannot_start "IPv6 cannot be closed"
fi
! as_agent curl -s -m 5 -o /dev/null --resolve example.com:443:1.1.1.1 https://example.com || cannot_start "the network is still open"
as_agent curl -s -m 15 -o /dev/null https://api.anthropic.com || cannot_start "api.anthropic.com cannot be reached"
echo "The network is closed, except: $ALLOW"

# The container is the boundary, so the rules and skills of the project itself may load.
as_agent sh -c 'mkdir -p ~/.claude; echo "{\"hasCompletedOnboarding\":true,\"projects\":{\"/work/project\":{\"hasTrustDialogAccepted\":true}}}" > ~/.claude.json'

as_agent sh -c 'mkdir -p ~/.claude/skills && cp -r /opt/run/plugin ~/.claude/skills/plan-run' # The context alarm.

"${AGENT[@]}" python3 /opt/run/run_units.py "$@" & # Not as_agent: the signal must reach the script itself.
run=$!
trap 'kill -TERM $run 2>/dev/null || true' TERM INT
while sleep 20; do save || true; done & # The work is there also if the computer stops.
saver=$!
code=0
wait $run || code=$?
while kill -0 $run 2>/dev/null; do wait $run || code=$?; done # A signal ends "wait" early.
kill $saver 2>/dev/null || true
wait $saver 2>/dev/null || true
save || true
as_agent sh -c 'git add -A && git diff --cached --binary HEAD' | cat > /out/uncommitted.patch || true
exit $code
