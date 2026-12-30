"""The parts of entrypoint.sh that read the input, close the network, save and start the run, alone in bash.

The functions take their input from their arguments and the standard streams, so the test needs
neither /proc nor iptables. Skipped on Windows: the entry point runs only in Linux.
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import git_maintenance  # noqa: E402

SCRIPT = ROOT / "tools/container/entrypoint.sh"


def part(pattern):
    text = SCRIPT.read_text(encoding="utf-8")
    return re.search(pattern, text, re.M | re.S).group()


def function(name):
    return part(rf"^{name}\(\) \{{.*?^\}}")


@unittest.skipIf(os.name == "nt", "the entry point runs in Linux")
class ContainerTest(unittest.TestCase):
    """Each case runs the functions of the entry point with bash, on the input of the boundary."""

    def setUp(self):
        git_maintenance.quiet(self)  # Git starts no background maintenance in the temporary repository.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def bash(self, script, stdin=b"", code=0):
        result = subprocess.run(["bash", "-c", script], input=stdin, capture_output=True, timeout=120)
        self.assertEqual(result.returncode, code, result.stderr.decode(errors="replace"))
        return result

    def head(self, *names, trap=False):
        pieces = ["set -Eeuo pipefail"] + [function(name) for name in names]
        if trap:
            pieces.append(part(r"^trap .*ERR$"))
        return "\n".join(pieces) + "\n"

    def mode(self, path):
        return oct(Path(path).stat().st_mode & 0o777)

    def repository(self, name):
        """Make a Git repository with one commit, in the folder of the case."""
        project = self.folder / name
        subprocess.run(["git", "init", "-q", str(project)], check=True, capture_output=True)
        for arguments in (("config", "user.name", "Test"), ("config", "user.email", "test@example.org"), ("commit", "-qm", "start", "--allow-empty")):
            subprocess.run(["git", "-C", str(project), *arguments], check=True, capture_output=True)
        return project

    def step_6(self):
        """The check of step 6, with the file that says that the host has IPv6 in the folder of the case."""
        (self.folder / "inet6").write_text("x", encoding="utf-8")
        return part(r"^network_rules ..rules.*?^fi$").replace("/proc/net/if_inet6", str(self.folder / "inet6"))

    def step_1(self, trap=False):
        """The check of step 1, on a text of mounts and a folder that the case prepares."""
        check = part(r"^kind_and_options=.*?^done")
        replaced = check.replace("/proc/mounts", str(self.folder / "mounts")).replace("/run/login", str(self.folder / "login"))
        return self.head("cannot_start", "memory_kind", trap=trap) + replaced + "\n"

    def test_a_step_that_fails_ends_with_two(self):
        head = self.head("cannot_start", trap=True)
        self.assertIn("Cannot start:", self.bash(head + "false", code=2).stderr.decode())
        self.assertIn("Cannot start:", self.bash(head + "broken() { false; }\nbroken", code=2).stderr.decode())
        script = self.head("cannot_start", "read_input", trap=True)
        stream = self.folder / "stream"
        stream.write_text("A=B\n\n", encoding="utf-8")
        # Not through a pipe: the entry point calls read_input alone, and one problem has one message.
        problem = self.bash(script + f"read_input {self.folder / 'missing/login'} {self.folder / 'bundle'} < {stream}", code=2)
        self.assertEqual(problem.stderr.decode().count("Cannot start:"), 1, problem.stderr.decode())
        self.assertEqual(SCRIPT.read_text(encoding="utf-8").count("( trap - ERR"), 2)  # Both subshells of read_input leave the report to the parent.
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("trap - ERR", text)  # The run answers for itself: the trap is gone when it starts.
        self.assertLess(text.index("trap - ERR"), text.index("run_units.py"))

    def test_memory_kind_finds_the_file_system_of_a_path(self):
        mounts = self.folder / "mounts"
        script = self.head("memory_kind")
        for kind in ("tmpfs", "overlay"):
            mounts.write_text(f"sysfs /sys sysfs rw 0 0\n{kind} /run {kind} rw,nosuid,noexec 0 0\n", encoding="utf-8")
            result = self.bash(script + f"memory_kind {mounts} /run/login")
            self.assertEqual(result.stdout.decode().strip(), f"{kind} rw,nosuid,noexec")

    def test_the_input_is_read_in_order(self):
        login, bundle = self.folder / "login", self.folder / "bundle"
        os.chmod(self.folder, 0o700)  # Step 1 makes the folder 700 before the input is read.
        script = self.head("cannot_start", "read_input")
        stream = f"printf 'A=B\\nC=D\\n\\n<blob>' | read_input {login} {bundle}"
        self.bash(script + stream)
        self.assertEqual(login.read_text(encoding="utf-8"), "A=B\nC=D\n")
        self.assertEqual(self.mode(login), "0o600")
        self.assertEqual(self.mode(self.folder), "0o700")
        self.assertEqual(bundle.read_bytes(), b"<blob>")
        self.assertEqual(self.mode(bundle), "0o644")  # agent must read the project.

    def test_a_bad_name_stops_with_two(self):
        script = self.head("cannot_start", "read_input")
        login, bundle = self.folder / "login", self.folder / "bundle"
        for line in ("a=b", "A-B=x", "FOO"):  # A line that is not NAME=value is not a line of the login.
            self.bash(script + f"printf '{line}\\n\\n' | read_input {login} {bundle}", code=2)
            self.assertFalse(login.exists())

    def test_a_stream_that_ends_early_stops_with_two(self):
        script = self.head("cannot_start", "read_input")
        login, bundle = self.folder / "login", self.folder / "bundle"
        self.bash(script + f"printf 'A=B\\nC=D' | read_input {login} {bundle}", code=2)
        self.assertFalse(login.exists())

    def test_a_login_folder_not_in_memory_stops_with_two(self):
        text = SCRIPT.read_text(encoding="utf-8")
        (self.folder / "mounts").write_text(f"sysfs /sys sysfs rw 0 0\noverlay {self.folder} overlay rw 0 0\n", encoding="utf-8")
        self.assertIn("Cannot start:", self.bash(self.step_1(), code=2).stderr.decode())
        # Nothing is written: the check comes before the input is read.
        self.assertLess(text.index("memory_kind /proc/mounts"), text.index("read_input /run/login"))

    def test_a_login_folder_without_noexec_stops_with_two(self):
        mounts = self.folder / "mounts"
        for options in ("rw,nosuid", "rw,noexec"):  # tmpfs alone is not enough: no exec and no suid too.
            mounts.write_text(f"tmpfs {self.folder} tmpfs {options} 0 0\n", encoding="utf-8")
            self.assertIn("Cannot start:", self.bash(self.step_1(), code=2).stderr.decode())

    def test_a_missing_file_of_mounts_stops_with_two(self):
        # The file of the mounts cannot be read: the substitution cannot be trusted, so the
        # report comes from the trap, once.
        problem = self.bash(self.step_1(trap=True), code=2)
        self.assertEqual(problem.stderr.decode().count("Cannot start:"), 1, problem.stderr.decode())

    def test_root_works_with_a_fixed_path(self):
        text = SCRIPT.read_text(encoding="utf-8")
        fixed = "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
        self.assertLess(text.index("IMAGE_PATH=$PATH"), text.index(fixed))  # The path of the image is kept first.
        self.assertLess(text.index(fixed), text.index("memory_kind /proc/mounts"))  # No command of root before the fixed PATH.
        self.assertLess(text.index("command -v python3"), text.index("as_agent git clone"))
        self.assertIn('AGENT_PATH="/home/agent/.local/bin:$IMAGE_PATH"', text)
        self.assertIn('"$PYTHON" /opt/run/run_units.py', text)  # The interpreter is resolved before anything of agent runs.
        self.assertNotIn("python3 /opt/run/run_units.py", text)  # PREPARE cannot put another program in its place.

    def test_step_9_gives_the_login_only_to_the_run(self):
        login, envout = self.folder / "login", self.folder / "env"
        block = part(r"^login=\(\)\n.*?^run=\$!")
        block = block.replace("/run/login/login", '"$LOGIN"')
        command = 'exec "${AGENT[@]}" env "PATH=$AGENT_PATH" "$PYTHON" /opt/run/run_units.py "$@"'
        self.assertIn(command, block)
        block = block.replace(
            command,
            'if [ -e "$LOGIN" ]; then echo "the file of the login is still there" >&2; exit 3; fi\n  exec env > "$ENVOUT"',
        )
        script = (
            self.head("cannot_start", trap=True)
            + f"LOGIN={login}\nENVOUT={envout}\nprintf 'A=B\\nC=D\\n' > \"$LOGIN\"\n"
            + block
            + f"""
wait "$run"
grep -qx 'A=B' "$ENVOUT" || {{ echo "the run has not A=B" >&2; exit 1; }}
grep -qx 'C=D' "$ENVOUT" || {{ echo "the run has not C=D" >&2; exit 1; }}
if env | grep -q '^A='; then echo "the parent has the login" >&2; exit 1; fi
if env | grep -q '^C='; then echo "the parent has the login" >&2; exit 1; fi
[ -z "$(trap -p ERR)" ] || {{ echo "the trap on ERR is still there" >&2; exit 1; }}
"""
        )
        self.bash(script)

    def test_a_login_value_travels_unchanged(self):
        login, bundle, envout = self.folder / "login", self.folder / "bundle", self.folder / "env"
        values = {
            "QUOTES": "it's \"mixed\"",
            "DOLLAR": "a$b ${C} $(pwd)",
            "SPACES": "two  words",
            "BACKSLASH": "a\\b\\c",
            "LEAD": "-dash -e",
            "EQUALS": "base64==",
            "ACCENT": "café-ün",
            "BIG": "x" * (100 * 1024),
        }
        stream = "".join(f"{name}={value}\n" for name, value in values.items()).encode("utf-8") + b"\n"
        script = self.head("cannot_start", "read_input")
        script += f"read_input {login} {bundle}\nwhile IFS= read -r line; do export \"$line\"; done < {login}\nenv > {envout}\n"
        self.bash(script, stdin=stream)
        text = envout.read_text(encoding="utf-8")
        for name, value in values.items():
            self.assertIn(f"{name}={value}\n", text, name)

    def test_the_code_of_a_run_that_ends_at_once_is_kept(self):
        script = f"""set -Eeuo pipefail
{function("code_of_run")}
( exit 7 ) & run=$!
code_of_run "$run" || code=$?
[ "$code" = 7 ] || {{ echo "the code of the run is $code, not 7" >&2; exit 1; }}
"""
        self.bash(script)

    def test_a_signal_during_the_wait_does_not_change_the_code_of_the_run(self):
        armed = self.folder / "armed"
        script = f"""set -Eeuo pipefail
{function("code_of_run")}
trap 'kill -TERM $run 2>/dev/null || true' TERM
{{ trap 'exit 0' TERM; : > "{armed}"; sleep 2; }} & run=$!
( n=0; while [ ! -e "{armed}" ] && [ $n -lt 200 ]; do sleep 0.05; n=$((n + 1)); done; kill -TERM $$ ) &
code=0
code_of_run "$run" || code=$?
[ "$code" = 0 ] || {{ echo "a run that ends well gives $code, not 0" >&2; exit 1; }}
"""
        self.bash(script)

    def test_a_run_that_is_killed_gives_137(self):
        armed = self.folder / "armed"
        # The marker exists only after the trap of the child. The sleep holds no pipe of the
        # capture, so a kill brings the end of the output at once.
        script = f"""set -Eeuo pipefail
{function("code_of_run")}
{{ trap '' TERM; : > "{armed}"; sleep 5 >/dev/null 2>&1; }} & run=$!
n=0
while [ ! -e "{armed}" ] && [ $n -lt 200 ]; do sleep 0.05; n=$((n + 1)); done
kill -TERM $run
kill -KILL $run
code_of_run "$run" || code=$?
[ "$code" = 137 ] || {{ echo "a killed run gives $code, not 137" >&2; exit 1; }}
"""
        self.bash(script)

    def test_the_loop_of_saves_stops_after_the_order_and_ends_its_save(self):
        out, stop = self.folder / "out", self.folder / "stop"
        out.mkdir()
        # The save waits for the file "go": the order always arrives while the save is still,
        # so no clock decides which save the loop makes.
        script = f"""set -Eeuo pipefail
save() {{
  echo x >> {out}/saves
  n=0
  while [ ! -e {out}/go ] && [ $n -lt 200 ]; do sleep 0.05; n=$((n + 1)); done
  : > {out}/ended
}}
{function("save_while_the_run_lives")}
save_while_the_run_lives 1 {stop} & saver=$!
n=0
while [ ! -e {out}/saves ] && [ $n -lt 200 ]; do sleep 0.05; n=$((n + 1)); done
: > {stop}
: > {out}/go
n=0
while kill -0 $saver 2>/dev/null && [ $n -lt 200 ]; do sleep 0.05; n=$((n + 1)); done
if kill -0 $saver 2>/dev/null; then echo "the loop of saves did not end" >&2; exit 1; fi
[ -e {out}/ended ] || {{ echo "the save in progress did not end" >&2; exit 1; }}
[ "$(cat {out}/saves)" = x ] || {{ echo "the loop made more than the save in progress" >&2; exit 1; }}
"""
        self.bash(script)

    def test_the_order_to_stop_comes_after_the_run(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertLess(text.index("save_while_the_run_lives 20 /out/stop"), text.index('code_of_run "$run"'))
        self.assertLess(text.index('code_of_run "$run"'), text.index(": > /out/stop"))
        # The order comes before the wait of the entry point: after it, the entry point would wait for a saver that never stops.
        self.assertLess(text.index(": > /out/stop"), text.index('while kill -0 "$saver"'))
        # The order is given once, and the file of the order is the file that the saver watches: the two
        # commands, counted by exact name, so a comment that names the path cannot move the count.
        self.assertEqual(len(re.findall(r": > /out/stop(?![\w.-])", text)), 1)
        self.assertEqual(len(re.findall(r"save_while_the_run_lives 20 /out/stop(?![\w.-])", text)), 1)
        self.assertNotIn("USR1", text)  # The order travels by the file alone: an engine can refuse a signal.

    def test_a_save_that_cannot_make_the_bundle_leaves_no_temporary_file(self):
        project = self.repository("project")
        save = function("save").replace("/work/project", str(project)).replace("/out/", f"{self.folder}/")
        script = f"""set -Eeuo pipefail
as_agent() {{ "$@"; }}
{save}
cd {project}
START=$(git rev-parse HEAD)
BRANCH=no-such-branch
git commit -qm unit --allow-empty
save || true
[ ! -e {self.folder}/result.tmp ] || {{ echo "the temporary file is still there" >&2; exit 1; }}
"""
        self.bash(script)

    def test_network_rules_refuse_dns_on_port_53_only(self):
        rules = self.bash(self.head("network_rules") + "network_rules 192.0.2.10 192.0.2.11").stdout.decode().splitlines()
        self.assertEqual(rules[-1], "-A OUTPUT -j REJECT")
        fifty_three = [rule for rule in rules if "--dport 53" in rule]
        self.assertEqual(
            fifty_three,
            ["-A OUTPUT -p udp --dport 53 -j REJECT", "-A OUTPUT -p tcp --dport 53 -j REJECT"],
        )
        self.assertLess(rules.index(fifty_three[-1]), rules.index("-A INPUT -i lo -j ACCEPT"))
        # No rule names an address of a DNS server: the only rules with an address accept port 443.
        self.assertEqual(
            [rule for rule in rules if " -d " in rule],
            [
                "-A OUTPUT -p tcp -d 192.0.2.10 --dport 443 -j ACCEPT",
                "-A OUTPUT -p tcp -d 192.0.2.11 --dport 443 -j ACCEPT",
            ],
        )
        ipv6 = self.bash(self.head("network_rules") + "network_rules").stdout.decode().splitlines()
        self.assertEqual(ipv6, [rule for rule in rules if " -d " not in rule])  # The rules that IPv6 gets: the same closure, no address.

    def test_a_state_of_the_project_that_cannot_be_read_stops_with_two(self):
        step_4 = part(r"^if \[ -n \"\$\{PREPARE.*?^fi$")
        head = self.head("cannot_start", trap=True) + 'as_agent() { "$@"; }\nAGENT_PATH=$PATH\nPREPARE=true\n'
        plain, dirty = self.folder / "plain", self.folder / "dirty"
        plain.mkdir()
        dirty.mkdir()
        subprocess.run(["git", "init", "-q", str(dirty)], check=True, capture_output=True)
        (dirty / "left").write_text("x", encoding="utf-8")
        problem = self.bash(head + f"cd {plain}\n" + step_4, code=2)
        self.assertEqual(problem.stderr.decode().count("Cannot start:"), 1, problem.stderr.decode())
        self.assertIn("the state of the project cannot be read", problem.stderr.decode())
        problem = self.bash(head + f"cd {dirty}\n" + step_4, code=2)
        self.assertEqual(problem.stderr.decode().count("Cannot start:"), 1, problem.stderr.decode())
        self.assertIn("the preparation changes files that Git does not ignore", problem.stderr.decode())

    def test_a_rule_of_the_network_that_fails_stops_with_two(self):
        step_6 = part(r"^network_rules ..rules.*?^fi$").replace("iptables", "false").replace("ip6tables", "false")
        script = self.head("cannot_start", "network_rules", trap=True) + "rules=()\n" + step_6 + "\n"
        problem = self.bash(script, code=2)
        self.assertEqual(problem.stderr.decode().count("Cannot start:"), 1, problem.stderr.decode())
        self.assertIn("the network cannot be closed", problem.stderr.decode())

    def test_the_ipv6_closure_feeds_the_rules_of_the_ipv6_set_to_ip6tables(self):
        commands = self.folder / "commands"
        record = (
            f'iptables() {{ echo "iptables $*" >> "{commands}"; }}\n'
            f'ip6tables() {{ echo "ip6tables $*" >> "{commands}"; }}\n'
        )
        script = self.head("cannot_start", "network_rules", trap=True) + record + "rules=(192.0.2.10)\n" + self.step_6() + "\n"
        self.bash(script)
        lines = commands.read_text(encoding="utf-8").splitlines()
        ipv6 = [line.removeprefix("ip6tables ") for line in lines if line.startswith("ip6tables ")]
        self.assertTrue(ipv6)  # The closure of IPv6 runs after the rules of IPv4 are set.
        # IPv6 gets the set with no address: what network_rules prints with no argument.
        self.assertEqual(ipv6, self.bash(self.head("network_rules") + "network_rules").stdout.decode().splitlines())
        self.assertIn("iptables -A OUTPUT -p tcp -d 192.0.2.10 --dport 443 -j ACCEPT", lines)
        self.assertNotIn("ip6tables -A OUTPUT -p tcp -d 192.0.2.10 --dport 443 -j ACCEPT", lines)

    def test_a_rule_of_the_ipv6_network_that_fails_stops_with_two(self):
        script = (
            self.head("cannot_start", "network_rules", trap=True)
            + "iptables() { :; }\nip6tables() { return 1; }\n"
            + "rules=()\n" + self.step_6() + "\n"
        )
        problem = self.bash(script, code=2)
        self.assertEqual(problem.stderr.decode().count("Cannot start:"), 1, problem.stderr.decode())
        self.assertIn("IPv6 cannot be closed", problem.stderr.decode())

    def test_a_patch_that_cannot_be_made_says_so_and_keeps_the_code_of_the_run(self):
        end = part(r"^if as_agent sh -c 'git add -A.*?^exit ..ode$").replace("/out/", f"{self.folder}/")
        plain = self.folder / "plain"
        plain.mkdir()
        # The block runs in a subshell, so that its exit does not end the case before its checks.
        script = f"""set -Eeuo pipefail
as_agent() {{ "$@"; }}
code=7
cd {plain}
result=0
( {end} ) || result=$?
[ "$result" = 7 ] || {{ echo "the code of the run is $result" >&2; exit 1; }}
[ ! -e {self.folder}/uncommitted.tmp ] || {{ echo "the temporary file is still there" >&2; exit 1; }}
"""
        problem = self.bash(script)
        self.assertEqual(problem.stderr.decode().count("cannot be made"), 1, problem.stderr.decode())

    def test_a_run_with_changes_that_are_not_committed_leaves_their_patch(self):
        project = self.repository("project")
        (project / "left").write_text("x", encoding="utf-8")
        end = part(r"^if as_agent sh -c 'git add -A.*?^exit ..ode$").replace("/out/", f"{self.folder}/")
        script = f"""set -Eeuo pipefail
as_agent() {{ "$@"; }}
code=0
cd {project}
result=0
( {end} ) || result=$?
[ "$result" = 0 ] || {{ echo "the code of the run is $result" >&2; exit 1; }}
[ -s {self.folder}/uncommitted.patch ] || {{ echo "the patch of the run is not there" >&2; exit 1; }}
[ ! -e {self.folder}/uncommitted.tmp ] || {{ echo "the temporary file is still there" >&2; exit 1; }}
"""
        self.bash(script)
        self.assertIn("left", (self.folder / "uncommitted.patch").read_text(encoding="utf-8"))

    def test_the_script_passes_bash_n(self):
        subprocess.run(["bash", "-n", str(SCRIPT)], check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
