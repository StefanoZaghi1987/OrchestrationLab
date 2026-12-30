#!/usr/bin/env bash
# Inside the container: read the login and the project from the standard input, prepare with an
# open network, close the network, and only then start the run as a user without rights.
# /in is read-only. Only root can open /out, and the host copies it.
set -Eeuo pipefail
cd /

cannot_start() {
  echo "Cannot start: $1" >&2
  exit 2
}
# The trap is the last net for the plain commands. A step inside a substitution or a subshell
# reports with its own || cannot_start: from there bash 3.2 cannot be stopped by the trap,
# and a trap inherited there would report the same problem twice.
trap 'cannot_start "the step at line $LINENO failed"' ERR

# Root works with a PATH that holds only the folders of the system, whoever built the image:
# PREPARE cannot put a program in front of it. The path of the image stays for PREPARE and the run.
IMAGE_PATH=$PATH
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# The interpreter of the run, resolved before anything of agent runs.
PYTHON=$(trap - ERR; command -v python3) || cannot_start "the image has no python3"

# Every function takes its input from its arguments and the standard streams, so that a test can
# run it alone: no global variable, no /proc, no iptables.
memory_kind() { # Print the kind and the options of the file system that holds PATH: its longest mount point in the text at MOUNTS.
  local mounts="$1" path="$2" device point kind options best="" kind_of_best="" options_of_best=""
  while read -r device point kind options _; do
    case $path in
      "$point"|"$point"/*) if [ ${#point} -gt ${#best} ]; then best=$point; kind_of_best=$kind; options_of_best=$options; fi ;;
    esac
  done < "$mounts"
  echo "$kind_of_best $options_of_best"
}

read_input() { # Read the stream on the standard input: the lines NAME=value before one empty line go to LOGIN, the rest goes to BUNDLE.
  local login="$1" bundle="$2" line lines=()
  while IFS= read -r line; do
    if [ -z "$line" ]; then
      ( trap - ERR  # One problem, one message: the parent reports it.
        umask 077  # Only root reads the login: the file is 600 in a folder that is 700.
        if [ ${#lines[@]} -gt 0 ]; then printf '%s\n' "${lines[@]}" > "$login"; else : > "$login"; fi ) || cannot_start "the login cannot be written"
      ( trap - ERR; umask 022; cat > "$bundle" ) || cannot_start "the bundle cannot be written"  # agent reads the project.
      return 0
    fi
    if [[ $line =~ ^[A-Z_][A-Z0-9_]*= ]]; then
      lines[${#lines[@]}]=$line
    elif [[ $line == *=* ]]; then
      cannot_start "the name of ${line%%=*} is not the name of a variable"
    else
      cannot_start "a line of the login has no ="
    fi
  done
  cannot_start "the stream ends before the empty line"
}

network_rules() { # Print the rules of iptables: the arguments are the addresses that port 443 may reach. With no address, nothing may be reached, as on IPv6.
  cat <<RULES
-P INPUT DROP
-P FORWARD DROP
-P OUTPUT DROP
-A OUTPUT -p udp --dport 53 -j REJECT
-A OUTPUT -p tcp --dport 53 -j REJECT
-A INPUT -i lo -j ACCEPT
-A OUTPUT -o lo -j ACCEPT
-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
RULES
  local address
  for address in "$@"; do
    echo "-A OUTPUT -p tcp -d $address --dport 443 -j ACCEPT"
  done
  echo "-A OUTPUT -j REJECT"
}

# Step 1: the login rests only in a folder in memory, mounted without exec and without suid.
kind_and_options=$(trap - ERR; memory_kind /proc/mounts /run/login)
case ${kind_and_options%% *} in
  tmpfs|ramfs) ;;
  *) cannot_start "/run/login is not in memory" ;;
esac
for wanted in noexec nosuid; do
  case ",${kind_and_options#* }," in
    *",$wanted,"*) ;;
    *) cannot_start "/run/login is not mounted $wanted" ;;
  esac
done
chmod 700 /run/login
read_input /run/login/login /in/project.bundle

# Step 2: the project is locked: nobody can change it.
chown root:root /in
chmod 555 /in

AGENT=(setpriv --reuid=agent --regid=agent --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs
  env HOME=/home/agent USER=agent)
AGENT_PATH="/home/agent/.local/bin:$IMAGE_PATH"  # The harness of the agent is there; only PREPARE and the run get it.
as_agent() { "${AGENT[@]}" "$@"; }

# Root never opens a file that the agent made: it only reads a pipe.
save() {
  local head
  head=$(as_agent git -C /work/project rev-parse HEAD) || return 0
  if [ "$head" != "${saved:-$START}" ]; then
    # HEAD too: a session can leave the branch. An earlier result stays if this one fails.
    if as_agent git -C /work/project bundle create -q - "$BRANCH" HEAD "^$START" | cat > /out/result.tmp \
      && mv /out/result.tmp /out/result.bundle; then
      saved=$head
    else
      rm -f /out/result.tmp
    fi
  fi
  as_agent sh -c 'cat /work/project/.git/run_units/*.log 2>/dev/null' | cat > /out/run.log || true
}

code_of_run() { # Wait for the process PID, also after a signal, and return its exit status: "wait" returns early after a signal, while the process is alive.
  local code=0
  while :; do
    wait "$1" && code=0 || code=$?
    kill -0 "$1" 2>/dev/null || break
  done
  return $code
}

save_while_the_run_lives() { # Save with the period of the first argument, in seconds, until the file of the second argument appears: a save in progress ends first.
  local waited=0
  while [ ! -e "$2" ]; do
    sleep 1
    waited=$((waited + 1))
    if [ "$waited" -ge "$1" ]; then save || true; waited=0; fi
  done
}

# Step 3: the project comes from the bundle, without its origin.
as_agent git clone -q --branch "$BRANCH" /in/project.bundle /work/project || cannot_start "the project cannot be copied"
as_agent git -C /work/project remote remove origin
START=$(trap - ERR; as_agent git -C /work/project rev-parse HEAD) || cannot_start "the head of the branch cannot be read"
cd /work/project

# Step 4: the preparation has an open network, and it never has the login.
if [ -n "${PREPARE:-}" ]; then
  echo "Preparing with an open network: $PREPARE"
  as_agent env "PATH=$AGENT_PATH" bash -c "$PREPARE" || cannot_start "the preparation failed"
  status=$(trap - ERR; as_agent git status --porcelain) || cannot_start "the state of the project cannot be read"
  [ -z "$status" ] || cannot_start "the preparation changes files that Git does not ignore"
fi

# Step 5: the allowed names get a fixed address, because the addresses are read once.
rules=()
for name in $ALLOW; do
  addresses=$(getent ahostsv4 "$name" | awk '{print $1}' | sort -u) || true
  [ -n "$addresses" ] || cannot_start "no address for $name"
  for address in $addresses; do
    echo "$address $name" >> /etc/hosts
    rules+=("$address")
  done
done

# Step 6: the network closes; DNS is refused on port 53, because a query can also carry data out.
network_rules ${rules[@]+"${rules[@]}"} | while read -r rule; do iptables $rule || exit 1; done || cannot_start "the network cannot be closed"
if [ -s /proc/net/if_inet6 ]; then
  network_rules | while read -r rule; do ip6tables $rule || exit 1; done || cannot_start "IPv6 cannot be closed"
fi

# Step 7: nothing goes out to an address that is not allowed, and the model can be reached.
! as_agent curl -s -m 5 -o /dev/null --resolve example.com:443:1.1.1.1 https://example.com || cannot_start "the network is still open"
as_agent curl -s -m 15 -o /dev/null https://api.anthropic.com || cannot_start "api.anthropic.com cannot be reached"
echo "The network is closed, except: $ALLOW"

# Step 8: the container is the boundary, so the rules and skills of the project itself may load.
as_agent sh -c 'mkdir -p ~/.claude; echo "{\"hasCompletedOnboarding\":true,\"projects\":{\"/work/project\":{\"hasTrustDialogAccepted\":true}}}" > ~/.claude.json'

as_agent sh -c 'mkdir -p ~/.claude/skills && cp -r /opt/run/plugin ~/.claude/skills/plan-run' # The context alarm.

# Step 9: root reads the login, deletes the file, and starts the run: the values exist only in the
# environment of the run, never on a command line.
login=()
[ -r /run/login/login ] || cannot_start "the file of the login is not there"
while IFS= read -r line; do login[${#login[@]}]=$line; done < /run/login/login
rm -f /run/login/login
trap - ERR  # From here the run answers for itself.
(
  for line in ${login[@]+"${login[@]}"}; do export "$line"; done
  exec "${AGENT[@]}" env "PATH=$AGENT_PATH" "$PYTHON" /opt/run/run_units.py "$@"
) &
run=$!
trap 'kill -TERM $run 2>/dev/null || true' TERM INT
save_while_the_run_lives 20 /out/stop & # The work is there also if the computer stops.
saver=$!
code=0
code_of_run "$run" || code=$?
: > /out/stop # The order to stop goes by a file: an engine can refuse a signal from one process of the boundary to another.
while kill -0 "$saver" 2>/dev/null; do wait "$saver" 2>/dev/null || true; done # The last save starts alone.
save || true
if as_agent sh -c 'git add -A && git diff --cached --binary HEAD' | cat > /out/uncommitted.tmp \
  && mv /out/uncommitted.tmp /out/uncommitted.patch; then
  :
else
  rm -f /out/uncommitted.tmp
  echo "the uncommitted patch cannot be made" >&2
fi
exit $code
