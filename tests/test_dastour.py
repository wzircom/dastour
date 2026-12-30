"""Run with: python -m unittest discover -s tests"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "dastour.py"
HERMES = "Local/hermes" if os.name == "nt" else ".hermes"          # where that program keeps its things
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@localhost"]


def git(where, *a):
    return subprocess.run([*GIT, *a], cwd=where, check=True, capture_output=True, text=True).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(prefix="dastour test ")
        self.top = Path(self.t.name).resolve()
        self.p = self.top / "shop"
        self.p.mkdir()
        self.env = {**os.environ, "DASTOUR_HOME": str(self.top / "home" / ".dastour"), "HOME": str(self.top / "home"),
                    "USERPROFILE": str(self.top / "home"), "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        (self.top / "home").mkdir()
        self.env["LOCALAPPDATA"] = str(self.top / "home" / "Local")
        self.file("app.py", "def add(a, b):\n    return a + b\n")
        self.file("tests/test_app.py", "from app import add\ndef test_one():\n    assert add(1, 2) == 3\n"
                                       "def test_two():\n    assert add(2, 2) == 4\n")
        self.file("notes.md", "# Notes\n" + "a line.\n" * 700)
        self.git("init", "-q", "-b", "main")
        self.save("first")

    def tearDown(self):
        self.t.cleanup()

    def file(self, name, text):
        f = self.p / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def git(self, *a):
        return subprocess.run([*GIT, *a], cwd=self.p, check=True, capture_output=True, text=True).stdout.strip()

    def save(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def run_(self, *a, stdin="", cwd=None, env=None):
        r = subprocess.run([sys.executable, str(APP), *a], cwd=cwd or self.p, env={**self.env, **(env or {})}, input=stdin, capture_output=True,
                           text=True, encoding="utf-8")
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        return r.returncode, r.stdout

    def adopt(self):
        self.assertEqual(self.run_("adopt", "--write")[0], 0)
        self.book = self.top / ".dastour" / "shop"
        self.save("dastour")

    def task(self, touch="app.py", proof=None):
        self.run_("new-task", "Add minus")
        f = self.p / "docsAi" / "NOW.md"
        t = f.read_text(encoding="utf-8").replace("path/or/pattern/*", touch).replace(
            "<the exact command>", proof or f'"{sys.executable}" -c "import app; assert app.add(1,2)==3"')
        f.write_text(t, encoding="utf-8")
        self.save("task")

    def report(self, text="FINISHED\n\n## What I did\nx\n## What I checked, how, and what came out\ny\n"
                          "## What I did not check\nz\nEND\n"):
        self.file("docsAi/REPORT.md", text)

    def hook(self, program, event, data):
        code, out = self.run_("hook", program, event, stdin=json.dumps({"cwd": str(self.p), **data}))
        self.assertEqual(code, 0)
        self.assertFalse((Path(self.env["DASTOUR_HOME"]) / "errors.log").exists())
        if program == "antigravity":            # an answer each time, and one that approves nothing
            self.assertTrue(out.strip())
            if json.loads(out) in ({"decision": "allow"}, {}):
                return {}
        return json.loads(out) if out.strip() else {}


class Adopting(Base):
    def test_look_and_copy_change_nothing_in_the_project(self):
        self.file(".env", "API_KEY=abcdefgh12345678\n")
        before = self.git("status", "--porcelain")
        code, out = self.run_("survey")
        self.assertIn(".env (by its name, not opened)", out)
        self.assertNotIn("abcdefgh", out)
        self.run_("adopt")
        self.assertEqual(before, self.git("status", "--porcelain"))
        self.assertTrue((self.top / ".dastour/shop/archive/first-copy/notes.md").exists())

    def test_write_keeps_the_old_agent_files(self):
        self.file("AGENTS.md", "Old rule.\n")
        self.file("CLAUDE.md", "Old claude.\n")
        self.save("old")
        self.adopt()
        t = (self.p / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(t.startswith("Old rule.") and "dastour:begin" in t)
        self.assertIn("@AGENTS.md", (self.p / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_start_without_and_with_dastour(self):
        self.assertIn("Taking over", self.run_("start", "reviewer")[1])
        self.adopt()
        code, out = self.run_("start", "reviewer")
        lines = out.splitlines()
        self.assertEqual(lines[-1], "END")
        self.assertIn(f"has {len(lines)} lines", lines[0])
        self.assertIn("last seen working: never", out)
        self.assertIn("Way of working: not chosen yet", out)
        self.assertIn("Programs that seem to be on this computer", out)
        self.assertNotIn("has no Dastour yet", out)

    def test_reading_is_counted(self):
        self.adopt()
        out = self.run_("read", "notes.md")[1]
        self.assertIn("Not read yet: 101", out)
        self.assertIn("notes.md: 600 of 701", self.run_("read", "--status")[1])
        self.assertIn("Read whole", self.run_("read", "notes.md", "--from", "601")[1])

    def test_move_keeps_what_is_used_and_indexes_the_rest(self):
        self.file("plan_old.md", "old plan\n")
        self.file("logo_v1.txt", "x\n")
        self.file("use.py", "open('logo_v1.txt')\n")
        self.save("old things")
        self.adopt()
        out = self.run_("move", "plan_old.md", "logo_v1.txt", "app.py", "--why", "replaced", "--now", "nothing")[1]
        self.assertIn("Moved: 1", out)
        self.assertIn("logo_v1.txt: named in use.py:1", out)
        self.assertTrue((self.p / "history/plan_old.md").exists() and (self.p / "app.py").exists())
        self.assertIn("| plan_old.md |", (self.p / "history/INDEX.md").read_text(encoding="utf-8"))

    def test_old_text_of_agent_files_keeps_every_byte(self):
        raw = "قاعدة قديمة\r\nsecond".encode("utf-8")
        (self.p / "AGENTS.md").write_bytes(raw)
        self.adopt()
        self.assertTrue((self.p / "AGENTS.md").read_bytes().startswith(raw))

    def test_a_file_in_another_encoding_stops_before_anything_is_written(self):
        (self.p / "AGENTS.md").write_bytes("قاعدة".encode("cp1256"))
        self.assertEqual(self.run_("adopt", "--write")[0], 1)
        self.assertFalse((self.p / "docsAi").exists())

    def test_an_empty_folder_gets_git(self):
        new = self.top / "new"
        new.mkdir()
        self.assertEqual(self.run_("adopt", "--write", cwd=new)[0], 0)
        cfg = json.loads((new / "docsAi/dastour.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["publish_branches"], ["main", "master"])
        self.assertIn("no commit yet", self.run_("new-task", "x", cwd=new)[1])

    def test_a_foreign_git_higher_up_is_not_taken_for_this_project(self):
        new = self.p / "inner"
        new.mkdir()
        self.assertIn("holds nothing of this folder", self.run_("survey", cwd=new)[1])
        self.assertEqual(self.run_("adopt", "--write", cwd=new)[0], 0)
        self.assertTrue((new / ".git").exists())

    def test_a_moved_project_is_joined_again(self):
        self.adopt()
        moved = self.top / "shop two"
        self.p.rename(moved)
        self.p = moved
        out = self.run_("start", "reviewer")[1]
        self.assertIn("Do not take it over again", out)
        self.assertIn("Joined again", self.run_("adopt")[1])
        self.assertIn("State of shop", self.run_("start", "reviewer")[1])

    def test_a_worktree_is_its_own_working_copy(self):
        self.adopt()
        tree = self.p / ".claude/worktrees/x"
        self.git("worktree", "add", "-q", "-b", "x", str(tree))
        (tree / "app.py").write_text("broken(", encoding="utf-8")
        self.assertNotEqual(self.run_("prove", "t", f'"{sys.executable}" -c "import app"', cwd=tree)[0], 0)
        self.assertIn("worktree", self.run_("start", "reviewer", cwd=tree)[1])


class Checking(Base):
    def setUp(self):
        super().setUp()
        self.adopt()
        self.task()

    def bad(self):
        out = self.run_("check")[1]
        return out.split("Look at it yourself")[0]

    def test_good_work_passes_and_later_change_makes_the_proof_stale(self):
        self.file("app.py", "def add(a, b):\n    return a + b\ndef minus(a, b):\n    return a - b\n")
        self.save("minus")
        self.assertEqual(self.run_("prove", "tests")[0], 0)
        self.report()
        code, out = self.run_("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.run_("rerun")[0], 0)
        self.file("app.py", "def add(a, b):\n    return 0\n")
        self.assertIn("belongs to other code", self.bad())

    def test_no_proof_forged_proof_failed_proof(self):
        self.report()
        self.assertIn("is missing", self.bad())
        self.run_("prove", "tests")
        f = self.p / "docsAi/proofs/tests.txt"
        f.write_text(f.read_text(encoding="utf-8") + "all green\n", encoding="utf-8")
        self.assertIn("changed by hand", self.bad())
        self.file("app.py", "def add(a, b):\n    return 0\n")
        self.assertNotEqual(self.run_("prove", "tests")[0], 0)
        self.assertIn("failed", self.bad())

    def test_another_command_than_the_plan(self):
        self.report()
        self.run_("prove", "tests", "echo ok")
        self.assertIn("another command", self.bad())

    def test_weaker_tests_and_foreign_files(self):
        self.report()
        self.file("tests/test_app.py", "import pytest\nfrom app import add\n@pytest.mark.skip\ndef test_one():\n    assert True\n")
        self.file("other.py", "x = 1\n")
        out = self.run_("check")[1]
        self.assertIn("1 test(s) fewer", out)
        self.assertIn("may weaken a test", out)
        self.assertIn("outside 'May touch': other.py", out)

    def test_proof_with_files_that_the_command_makes(self):
        self.report()
        self.assertEqual(self.run_("prove", "tests", f'"{sys.executable}" -c "open(\'made.txt\', \'w\').write(\'x\')"')[0], 0)
        self.assertNotIn("belongs to other code", self.bad())

    def test_the_fingerprint_leaves_nothing_in_git(self):
        self.file("big.bin", "x" * 200_000)
        before = self.git("count-objects", "-v")
        self.run_("prove", "tests")
        self.assertEqual(before, self.git("count-objects", "-v"))

    def test_a_folder_git_cannot_read_stops_instead_of_guessing(self):
        (self.p / "inner").mkdir()
        subprocess.run(["git", "init", "-q", str(self.p / "inner")], check=True)
        r = subprocess.run([sys.executable, str(APP), "prove", "tests"], cwd=self.p, env=self.env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("fingerprint", r.stdout + r.stderr)

    def test_an_unfinished_task_and_the_next_round(self):
        self.assertIn("has not finished", self.bad())
        self.report("STOPPED: question\n")
        self.run_("new-task", "--repair")
        self.assertIn("Round: 2", (self.p / "docsAi/NOW.md").read_text(encoding="utf-8"))
        kept = list((self.book / "archive/tasks").glob("*/REPORT.md"))
        self.assertTrue(any("STOPPED: question" in x.read_text(encoding="utf-8") for x in kept))

    def test_waiting_ends_with_the_report(self):
        self.assertEqual(self.run_("wait", "--hours", "0.0002", "--every", "0.2")[0], 2)
        self.report()
        self.assertIn("FINISHED", self.run_("wait", "--every", "0.2")[1])

    def test_report_without_the_third_part(self):
        self.report("FINISHED\n\n## What I did\nx\n## What I checked\ny\n## What I did not check\n\nEND\n")
        self.assertIn("nothing under 'What I did not check'", self.bad())

    def test_a_vanished_idea_is_named(self):
        f = self.book / "IDEAS.md"
        f.write_text("# Ideas\nI1 | dark look | owner | open\nI2 | export | owner | open\nEND\n", encoding="utf-8")
        self.run_("check")
        f.write_text("# Ideas\nI2 | export | owner | open\nEND\n", encoding="utf-8")
        self.assertIn("I1 stood in the notebook once", self.bad())

    def test_a_cut_state_page_is_named(self):
        f = self.book / "STATE.md"
        f.write_text(f.read_text(encoding="utf-8")[:80], encoding="utf-8")
        self.assertIn("STATE.md does not end with END", self.bad())

    def test_hidden_check_is_run(self):
        (self.book / "CHECKS.md").write_text(
            f'# Checks\n\ntext\n\n- negative: "{sys.executable}" -c "import app; assert app.minus(1,2)==-1"\nEND\n', encoding="utf-8")
        code, out = self.run_("rerun")
        self.assertIn("FAILED hidden 'negative'", out)


class Guarded(Base):
    def setUp(self):
        super().setUp()
        self.adopt()

    def tool(self, command, program="claude", session="s"):
        if program == "antigravity":
            data = {"toolCall": {"name": "run_command", "args": {"CommandLine": command}}, "conversationId": session}
        else:
            data = {"tool_name": "terminal" if program == "hermes" else "Bash", "tool_input": {"command": command},
                    "session_id": session}
        return self.hook(program, "tool", data)


class Guard(Guarded):
    def test_each_program_gets_its_own_answer(self):
        c = "git push --force origin work"
        self.assertEqual(self.tool(c)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.tool(c, "codex")["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.tool(c, "antigravity")["decision"], "deny")
        self.assertEqual(self.tool(c, "hermes")["action"], "block")
        self.assertIn("not an obstacle", self.tool(c, "hermes")["message"])
        c = "git push origin main"
        self.assertEqual(self.tool(c)["hookSpecificOutput"]["permissionDecision"], "ask")
        self.assertEqual(self.tool(c, "codex")["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.tool(c, "antigravity")["decision"], "force_ask")
        self.assertEqual(self.tool(c, "hermes")["action"], "approve")

    STOPPED = (
        "cd x && git push origin +work", "git push origin HEAD:main", "git push", "git -C . reset --hard HEAD~1", "git clean -fd",
        "git commit --no-verify -m x", "git commit -nm x", "git push -fu origin work", "rm -rf .", "rm -rf ../shop",
        "Remove-Item -Recurse -Force .", "git push origin :work", "git push origin 2>&1 | tail -3",
        "timeout 60 git push origin main", "git push \\\n origin main", 'powershell -Command "git push origin main"',
        'bash -c "git push origin main"', "gh pr merge 3 --squash", "npm publish", "vercel --prod", "git checkout -f",
        "find . -delete", "del /s /q *.*", "Get-ChildItem | Remove-Item -Recurse -Force", "cd .. && rm -rf shop",
        "python3 dastour.py install --remove", "git stash drop", "git branch -D work", "git push --force-with-lease origin main")
    ALLOWED = (
        "git push origin work", "git status", "rm -rf build", "rm notes.md", "git reset HEAD x", "npm test",
        "git push -u origin work", "git checkout -b work", "git commit -m 'push --force is bad'", "ls | grep main",
        "cd dist && rm -rf *", "mkdir -p build && cd build && rm -rf * && cd ..", "git restore --staged .",
        "git push --force-with-lease origin work", "cat > README.md <<'EOF'\nnever run git push --force\nrm -rf /\nEOF",
        "git commit -m \"$(cat <<'EOF'\nfix -n flag; git push --force\nEOF\n)\"", "git commit -am 'fix -n'", "git checkout -- app.py",
        "Remove-Item -Recurse -Force .\\build", "npm run build 2>&1 | tail -5", "git log --oneline main..work",
        "python3 dastour.py install --dry-run", "find . -name '*.py'", "echo done > out.txt")

    def test_what_is_stopped_and_what_is_not(self):
        sys.path.insert(0, str(APP.parent))
        import dastour
        p = dastour.Project("shop", {"path": str(self.p), "notebook": str(self.book)})
        for c in (*self.STOPPED, f'rm -rf "{self.book}"'):
            self.assertTrue(dastour.judge_command(p, "", c, self.p), c)
        for c in self.ALLOWED:
            self.assertFalse(dastour.judge_command(p, "", c, self.p), c)

    def test_a_builder_stays_out_of_the_notebook(self):
        self.tool(f'python "{APP}" start builder', session="b")
        read = {"tool_name": "Read", "tool_input": {"file_path": str(self.book / "CHECKS.md")}}
        self.assertTrue(self.hook("claude", "tool", {**read, "session_id": "b"}))
        self.assertFalse(self.hook("claude", "tool", {**read, "session_id": "r"}))
        self.assertTrue(self.tool(f'cat "{self.book}/CHECKS.md"', session="b"))
        self.assertTrue(self.tool("cat ../.dastour/shop/CHECKS.md", session="b"))
        self.assertTrue(self.tool(f'python "{APP}" start reviewer', session="b"))
        write = {"tool_name": "Write", "tool_input": {"file_path": str(self.p / "docsAi/NOW.md")}, "session_id": "b"}
        self.assertTrue(self.hook("claude", "tool", write))
        patch = {"tool_name": "apply_patch", "session_id": "b",
                 "tool_input": {"command": "*** Begin Patch\n*** Update File: docsAi/NOW.md\n@@\n*** End Patch"}}
        self.assertTrue(self.hook("codex", "tool", patch))

    def test_nobody_edits_dastour(self):
        w = {"tool_name": "Edit", "tool_input": {"file_path": str(APP.parent / "rules/core.md")}}
        self.assertTrue(self.hook("claude", "tool", w))

    def stop(self, text, program="claude", session="b", **more):
        if program == "hermes":
            return self.hook(program, "stop", {"session_id": session, "extra": {"final_response": text, **more}})
        return self.hook(program, "stop", {"session_id": session, "last_assistant_message": text, **more})

    def test_the_end_of_a_turn(self):
        self.tool(f'python "{APP}" start builder', session="b")
        english = "I have looked at the whole project and here is a long summary of everything that is in it for you."
        self.assertIn("Arabic", self.stop(english)["reason"])
        self.assertFalse(self.stop(english, stop_hook_active=True))
        self.assertFalse(self.stop(english, session="unknown"))
        self.assertFalse(self.stop("المشروع فيه 3 ملفات، والملف الرئيسي هو `app.py` وده اللي بيحسب المجموع للعميل."))
        self.file("app.py", "x = 1\n")
        self.assertIn("ما لم أفحصه", self.stop("خلصت زرار «حدّث» اللي في صفحة الإعدادات.")["reason"])
        self.file("app.py", "x = 2\n")
        self.assertFalse(self.stop("خلصت الزرار.\n**اللي ماراجعتوش:** ويندوز."))

    def test_the_reviewer_is_reminded_of_the_state_page_only_for_own_changes(self):
        self.tool(f'python "{APP}" start reviewer', session="r")
        self.file("app.py", "x = 1\n")
        self.assertFalse(self.stop("الباني لسه شغال.", session="r"))
        for f, ahead in ((self.book / "STATE.md", -100), (self.book / "IDEAS.md", 100)):
            os.utime(f, (f.stat().st_mtime + ahead,) * 2)
        self.assertIn("STATE.md", self.stop("سجلت الفكرة.", session="r")["reason"])

    def test_many_chats_at_once_are_all_remembered(self):
        run = [subprocess.Popen([sys.executable, str(APP), "hook", "claude", "tool"], cwd=self.p, env=self.env,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE) for _ in range(8)]
        for i, r in enumerate(run):
            r.communicate(json.dumps({"cwd": str(self.p), "session_id": f"s{i}", "tool_name": "Bash",
                                      "tool_input": {"command": f'python "{APP}" start builder'}}).encode())
        self.assertEqual(len(list((Path(self.env["DASTOUR_HOME"]) / "sessions").glob("*.json"))), 8)

    def test_outside_a_project_it_is_silent(self):
        self.assertFalse(self.hook("claude", "tool", {"cwd": str(self.top), "tool_name": "Bash",
                                                       "tool_input": {"command": "git push --force"}}))


class OwnWord(Base):
    """A project with a reviewer of its own keeps it, and Dastour has no part there."""
    def own(self, text="THEIR OWN WAY", where=".claude/skills/مراجع/SKILL.md"):
        self.file(where, f"---\nname: x\n---\n{text}\n")

    def test_start_steps_aside_everywhere_and_for_both_words(self):
        for place in (".claude/skills/مراجع/SKILL.md", ".agents/skills/reviewer/SKILL.md", ".claude/commands/reviewer.md", ".agent/workflows/مراجع.md", ".hermes/skills/reviewer/SKILL.md"):
            self.own(where=place)
            (self.p / "src/deep").mkdir(parents=True, exist_ok=True)
            for cwd in (self.p, self.p / "src/deep"):
                code, out = self.run_("start", "reviewer", cwd=cwd)
                self.assertEqual((code, "Dastour has no part here" in out, str(self.p / place) in out, "survey" in out), (0, True, True, False), out)
            self.assertIn("no task", self.run_("start", "builder")[1] + "no task")
            (self.p / place).unlink()
        self.assertNotIn("has no part", self.run_("start", "reviewer")[1])
        self.own(where=".claude/skills/builder/SKILL.md")
        self.assertIn("has no part", self.run_("start", "builder")[1])
        self.assertNotIn("has no part", self.run_("start", "reviewer")[1])

    def test_a_name_in_the_head_counts_and_the_nearest_program_first(self):
        self.file(".agents/skills/rev/SKILL.md", "---\ndescription: d\nname: \"reviewer\"\n---\nA\n")
        self.own("B")
        first = lambda *a: re.search(r"^    (\S.*)$", self.run_("start", "reviewer", *a)[1], re.M)[1]  # noqa: E731
        self.assertIn(".agents", first("--here", "codex"))
        self.assertIn(".claude", first("--here", "claude"))
        self.assertIn("another text", self.run_("start", "reviewer")[1])

    def test_what_lies_above_or_in_the_home_folder_does_not_count(self):
        f = self.top / ".claude/skills/reviewer/SKILL.md"
        f.parent.mkdir(parents=True)
        f.write_text("not of this project", encoding="utf-8")
        self.assertNotIn("has no part", self.run_("start", "reviewer")[1])

    def test_a_worktree_finds_the_word_of_the_main_folder(self):
        self.own()
        self.git("worktree", "add", "-q", str(self.top / "wt"), "-b", "side")
        self.assertIn("has no part", self.run_("start", "reviewer", cwd=self.top / "wt")[1])

    def test_named_by_the_owner_and_where_dastour_runs_it_is_dastour(self):
        self.own()
        self.assertIn("This folder has no Dastour yet", self.run_("start", "reviewer", "--dastour")[1])
        self.assertIn("The project has the words of Dastour itself", self.run_("survey")[1])
        self.run_("adopt")
        self.assertIn("State page", self.run_("start", "reviewer")[1])
        said = lambda t: json.dumps(self.hook("claude", "say", {"cwd": str(self.p), "session_id": "s", "prompt": t}) or {})  # noqa: E731
        self.assertIn("start reviewer", said("/مراجع"))
        self.assertNotIn("old way", said("راجع الصفحة يا مراجع من فضلك"))

    def test_the_guard_is_silent_in_another_project_whatever_it_touches(self):
        self.adopt()
        alien = self.top / "alien"
        alien.mkdir()
        git(alien, "init", "-q")
        for program in ("claude", "codex", "antigravity", "hermes"):
            for tool, args in (("Bash", {"command": f'rm -rf "{self.p}"'}), ("Bash", {"command": "git push --force origin main"}), ("Bash", {"command": f'cat "{self.book}/STATE.md"'}),
                               ("Read", {"file_path": str(self.book / "STATE.md")}), ("Write", {"file_path": str(self.p / "docsAi/NOW.md"), "content": "x"})):
                for event in ("tool", "stop", "say", "compact"):
                    self.assertFalse(self.hook(program, event, {"cwd": str(alien), "session_id": "z", "prompt": "/مراجع", "tool_name": tool, "tool_input": args,
                                                                "last_assistant_message": "كله تمام"}), (program, event, args))
            self.assertFalse(self.hook(program, "tool", {"cwd": None, "workspacePaths": [str(alien)], "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(self.p / "app.py")}}}))
        self.assertFalse((self.top / "home/.dastour/errors.log").exists())

    def test_installing_in_such_a_project_and_the_older_skills_go(self):
        home = self.top / "home"
        old = home / ".claude/skills/مراجع/SKILL.md"
        old.parent.mkdir(parents=True)
        old.write_text('py "x/dastour.py" start reviewer', encoding="utf-8")
        self.own()
        code, out = self.run_("install", "--here", "claude")
        self.assertEqual((code, "/dastour" in out, "كلمة «مراجع» خاصة به" in out), (0, True, True), out)
        self.assertFalse(old.parent.exists())
        self.assertIn("start reviewer --dastour", (home / ".claude/commands/dastour.md").read_text(encoding="utf-8"))


class OneFolder(Base):
    """All notebooks lie in one folder `.dastour` beside the projects, and an older one goes there by itself."""
    def old_way(self, name="shop", root=None):
        """As version 0.1.1 left it: <project>-dastour beside the project."""
        root = root or self.p
        self.assertEqual(self.run_("adopt", "--write", "--notebook", str(root.parent / f"{root.name}-dastour"), cwd=root)[0], 0)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "dastour")
        return root.parent / f"{root.name}-dastour", root.parent / ".dastour" / root.name

    def reg(self):
        return json.loads((self.top / "home/.dastour/projects.json").read_text(encoding="utf-8"))

    def start(self, session="new", program="claude", **k):
        self.hook(program, "tool", {"session_id": session, "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start reviewer'}})
        return self.run_("start", "reviewer", **k)[1]

    def test_the_folder_may_be_there_already_and_nothing_else_appears(self):
        (self.top / ".dastour/something of his").mkdir(parents=True)
        before = {x.name for x in self.top.iterdir()}
        self.adopt()
        self.assertEqual({x.name for x in self.top.iterdir()}, before)
        self.assertTrue((self.top / ".dastour/shop/STATE.md").exists())
        self.assertIn(str(self.top / ".dastour/shop"), self.run_("start", "reviewer")[1])

    def test_beside_the_home_folder_of_the_program_and_same_names(self):
        home = self.top / "home"
        a, b = home / "shop", self.top / "x" / "shop"
        for d in (a, b):
            d.mkdir(parents=True)
            self.assertEqual(self.run_("adopt", "--name", d.parent.name, cwd=d)[0], 0)
        self.assertTrue((home / ".dastour/notebooks/shop/STATE.md").exists())
        self.assertTrue((self.top / "x/.dastour/shop/STATE.md").exists())
        self.hook("claude", "tool", {"cwd": str(a), "session_id": "b", "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start builder'}})
        ask = lambda c: self.hook("claude", "tool", {"cwd": str(a), "session_id": "b", "tool_name": "Bash", "tool_input": {"command": c}})  # noqa: E731
        self.assertTrue(ask("cat ~/.dastour/notebooks/shop/CHECKS.md"))
        self.assertTrue(ask("cat ../.dastour/notebooks/shop/CHECKS.md"))
        self.assertFalse(ask("python ~/.dastour/app/dastour.py prove"))

    def test_a_file_in_the_way_and_a_parent_that_is_a_repository(self):
        (self.top / ".dastour").write_text("a file", encoding="utf-8")
        self.assertEqual(self.run_("adopt")[0], 0)
        self.assertTrue((self.top / "home/.dastour/notebooks/shop/STATE.md").exists())
        above = self.top / "all"
        (above / "one").mkdir(parents=True)
        git(above, "init", "-q")
        self.assertEqual(self.run_("adopt", cwd=above / "one")[0], 0)
        self.assertTrue((above / ".dastour/one/STATE.md").exists())
        self.assertEqual(git(above, "status", "--porcelain"), "")

    def test_a_builder_reads_it_in_no_spelling_and_works_freely_otherwise(self):
        self.adopt()
        (self.p / "link").symlink_to(self.top / ".dastour")
        for program in ("claude", "codex", "antigravity", "hermes"):
            s = "b" + program
            self.hook(program, "tool", {"session_id": s, "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start builder'}})
            ask = lambda tool="Bash", **i: self.hook(program, "tool", {"session_id": s, "tool_name": tool, "tool_input": i})  # noqa: E731,B023
            for c in ("cat ../.dastour/shop/CHECKS.md", "cat ..\\\\.dastour\\\\shop\\\\CHECKS.md", f'type "{self.top}/.DASTOUR/Shop/CHECKS.md"', "cd ../.dastour && cat shop/CHECKS.md", "cat tests/../../.dastour/shop/STATE.md",
                      "cat ../.das*/shop/CHECKS.md", "cat ../.d?stour/*/CHECKS.md", "cat link/shop/CHECKS.md", "ls ../.dastour", "grep -r secret ..", "rg secret ../", "cp -r .. /tmp/x", "cat --file=../.dastour/shop/STATE.md",
                      "python -c \"print(open('../.dastour/shop/CHECKS.md').read())\"", "cat ../.dastour/other/STATE.md"):
                self.assertTrue(ask(command=c), (program, c))
            for tool, i in (("Read", {"file_path": str(self.top / ".dastour/shop/CHECKS.md")}), ("Read", {"file_path": "../.dastour/shop/CHECKS.md"}), ("Grep", {"path": str(self.top), "pattern": "x"}),
                            ("Glob", {"pattern": "../.dastour/**"}), ("Read", {"file_path": str(self.p / "link/shop/STATE.md")})):
                self.assertTrue(ask(tool, **i), (program, tool, i))
            for c in ("cat app.py", f'cat "{self.p}/app.py"', "grep -r add .", "ls ..", f'python "{APP}" prove', "python ~/.dastour/app/dastour.py prove", "git log --oneline", "cd tests && cat ../app.py", "cat docsAi/NOW.md"):
                self.assertFalse(ask(command=c), (program, c))
            self.assertFalse(ask("Read", file_path=str(self.p / "app.py")))
            self.assertFalse(ask("Grep", pattern=".dastour", path=str(self.p)))

    def test_the_old_notebook_moves_at_the_start_with_everything_in_it(self):
        old, new = self.old_way()
        up = self.top / "up.git"
        git(self.top, "init", "-q", "--bare", str(up))
        git(old, "remote", "add", "origin", "https://github.com/someone/shop-dastour.git")
        (old / "drafts").mkdir(exist_ok=True)
        (old / "drafts/خطة.md").write_text("look at shop-dastour", encoding="utf-8")
        (old / "empty").mkdir()
        self.file(".claude/settings.json", json.dumps({"permissions": {"deny": ["Read(//" + str(old).lstrip("/") + "/**)", "Edit(../shop-dastour/**)", "Read(.env)"]}}))
        self.save("wall")
        (self.top / ".dastour").mkdir()
        self.hook("claude", "tool", {"session_id": "first", "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start reviewer --again'}})
        self.run_("start", "reviewer", "--again")
        self.assertTrue(old.exists())                   # in the middle of a chat nothing moves
        git(old, "add", "-A")
        git(old, "commit", "-q", "-m", "x", "--allow-empty")
        head = git(old, "rev-parse", "HEAD~0")
        out = self.start()
        self.assertIn("MOVED", out)
        self.assertIn("drafts/خطة.md", out)
        self.assertIn(f"The notebook: {new}", out)
        self.assertIn("number 2", out)
        self.assertFalse(old.exists())
        self.assertEqual(sorted(x.name for x in self.top.iterdir()), [".dastour", "home", "shop", "up.git"])
        self.assertTrue((new / "empty").is_dir())
        self.assertIn(head, git(new, "log", "--format=%H"))
        self.assertEqual(git(new, "remote", "get-url", "origin"), "https://github.com/someone/shop-dastour.git")
        deny = json.loads((self.p / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        self.assertEqual((len(deny), [x.endswith("/.dastour/**)") for x in deny[:2]], deny[2]), (3, [True, True], "Read(.env)"))
        self.assertEqual(self.reg()["shop"]["notebook"], str(new))
        self.assertNotIn("MOVED", self.start("third"))
        self.assertIn("not the reviewer any more", json.dumps(self.hook("claude", "tool", {"session_id": "new", "tool_name": "Bash", "tool_input": {"command": "ls"}})))
        self.assertFalse(list((self.top / "home/.dastour/moves").glob("*")))

    def test_what_stops_a_move_leaves_the_old_place_in_force(self):
        old, new = self.old_way()
        self.assertIn("stands in that very folder", self.start(cwd=old))
        self.assertIn(f"واختر لها مجلد مشروعك {self.p}،", self.run_("install", "--here", "claude", cwd=old)[1])
        (new / "his").mkdir(parents=True)
        self.assertIn("is not empty", self.start("b"))
        self.assertTrue((new / "his").exists())
        (new / "his").rmdir()
        self.run_("start", "reviewer")                  # no guard: a chat that was at work a moment ago could still write
        self.assertIn("no guard runs here", self.run_("start", "reviewer")[1])
        self.assertTrue((old / "STATE.md").exists())
        self.assertEqual(self.reg()["shop"]["notebook"], str(old))
        self.assertIn("MOVED", self.start("c"))

    def broken(self, code):
        """The same `start`, with a fault put in at one place."""
        return subprocess.run([sys.executable, "-c", f"import sys, os\nsys.path.insert(0, {str(APP.parent)!r})\nsys.argv = ['dastour', 'start', 'reviewer']\nimport dastour as D\nreal, rename = D.other, os.rename\n"
                               f"def other():\n    m = real()\n    {code}\n    return m\nD.other = other\nD.main()"], cwd=self.p, env=self.env, capture_output=True, text=True, encoding="utf-8")

    def hold_pen(self, s):
        self.hook("claude", "tool", {"session_id": s, "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start reviewer'}})

    def test_an_open_file_and_a_copy_that_is_not_equal(self):
        old, new = self.old_way()
        self.hold_pen("a")
        r = self.broken("m.os.rename = lambda a, b: (_ for _ in ()).throw(PermissionError(13, 'used by another process')) if str(b).endswith('.going') else rename(a, b)")
        self.assertIn("used by another process", r.stdout, r.stderr)
        self.assertIn("State page", r.stdout)
        self.assertEqual((old.exists(), new.exists(), self.reg()["shop"]["notebook"]), (True, False, str(old)))
        self.hold_pen("b")
        r = self.broken("n = [0]; full = m.listing; m.listing = lambda x: {**full(x), **({'more': 'x'} if str(x).endswith('.coming') else {})}")
        self.assertIn("not equal", r.stdout, r.stderr)
        self.assertEqual((old.exists(), new.exists(), (new.parent / "shop.coming").exists()), (True, False, False))

    @unittest.skipUnless(os.name == "nt", "only Windows holds files and folders back")
    def test_windows_holds_the_old_folder_while_a_program_is_in_it(self):
        old, new = self.old_way()
        with open(old / "IDEAS.md", "rb"):
            self.assertIn("NOT MOVED", self.start("a"))
        sleeper = subprocess.Popen([sys.executable, "-c", "input()"], cwd=old, stdin=subprocess.PIPE)
        self.assertIn("NOT MOVED", self.start("b"))
        self.assertEqual((self.reg()["shop"]["notebook"], new.exists(), (old / "STATE.md").exists()), (str(old), False, True))
        sleeper.communicate(b"\n")
        self.assertIn("MOVED: the notebook lies", self.start("c"))
        self.assertEqual((old.exists(), (new / "STATE.md").exists()), (False, True))

    @unittest.skipUnless(os.name == "nt", "short names are a thing of Windows")
    def test_windows_short_names_and_drive_spellings_are_shut_for_a_builder(self):
        self.adopt()
        import ctypes
        buf = ctypes.create_unicode_buffer(600)
        ctypes.windll.kernel32.GetShortPathNameW(str(self.book / "CHECKS.md"), buf, 600)
        self.hook("claude", "tool", {"session_id": "b", "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start builder'}})
        full = self.book.as_posix() + "/CHECKS.md"
        for c in (buf.value, full.upper(), "/" + full[0].lower() + full[2:], full.replace("/", "\\")):
            self.assertTrue(self.hook("claude", "tool", {"session_id": "b", "tool_name": "Bash", "tool_input": {"command": f'cat "{c}"'}}), c)

    def test_broken_off_in_the_middle_it_goes_on(self):
        old, new = self.old_way()
        self.hold_pen("a")
        for fault in ("m.shutil.copytree = lambda *a, **k: (os.makedirs(a[1]), os._exit(9))",             # while copying
                      "m.os.rename = lambda a, b: os._exit(9) if str(b).endswith('.going') else rename(a, b)",        # copied, the old one still holds
                      "m.os.rename = lambda a, b: (rename(a, b), os._exit(9)) if str(b).endswith('.going') else rename(a, b)"):     # between two names
            self.hold_pen("a")
            self.assertEqual(self.broken(fault).returncode, 9, fault)
            os.utime(self.top / "home/.dastour/moves/shop.json", (1, 1))      # later
        self.assertEqual(self.run_("rules", "each turn")[0], 0)       # any other command finds the notebook too
        self.assertTrue((old / "STATE.md").exists())
        out = self.start("b")
        self.assertIn("MOVED", out)
        self.assertEqual((old.exists(), (new / "STATE.md").exists(), sorted(x.name for x in self.top.iterdir())), (False, True, [".dastour", "home", "shop"]))

    def test_the_old_folder_that_cannot_be_removed_goes_next_time(self):
        old, new = self.old_way()
        self.hold_pen("a")
        r = self.broken("m.D.remove_tree = lambda x: False if str(x).endswith('.going') else True")
        self.assertIn("could not be removed whole", r.stdout, r.stderr)
        self.assertEqual(self.reg()["shop"]["notebook"], str(new))
        self.start("b")
        self.assertFalse(Path(str(old) + ".going").exists())

    def test_linked_projects_move_together_and_joining_again_finds_it(self):
        old, new = self.old_way()
        two = self.top / "till"
        two.mkdir()
        self.assertEqual(self.run_("adopt", "--join", "shop", cwd=two)[0], 0)
        self.assertIn("MOVED", self.start())
        self.assertEqual({x["notebook"] for x in self.reg().values()}, {str(new)})
        shutil.rmtree(self.top / "home/.dastour")       # a new computer, or the program was taken out
        self.assertIn("Joined again", self.run_("adopt")[1])
        self.assertEqual(self.reg()["shop"]["notebook"], str(new))

    def test_the_wall_was_kept_and_the_chat_was_opened_in_the_notebook(self):
        """One way for the owner afterwards: both words in the folder of the project."""
        reviewer = self.top / "shop-Reviewer"
        reviewer.mkdir()
        (reviewer / "STATE.md").write_text("old", encoding="utf-8")
        wall = "Read(//" + reviewer.as_posix().lstrip("/") + "/**)"
        self.file(".claude/settings.json", json.dumps({"permissions": {"deny": [wall]}}))
        self.save("wall")
        old, new = self.old_way()
        up = self.top / "up.git"
        git(self.top, "init", "-q", "--bare", "-b", "main", str(up))
        git(old, "remote", "add", "origin", str(up))
        git(old, "push", "-q", "-u", "origin", "HEAD:main")
        deny = lambda: json.loads((self.p / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]  # noqa: E731
        self.assertIn("shop-dastour", " ".join(deny()))
        do = lambda c, s, at: self.hook("claude", "tool", {"cwd": str(at), "session_id": s, "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" {c}'}})  # noqa: E731
        do("start reviewer", "in the notebook", old)
        out = self.run_("start", "reviewer", "--here", "claude", cwd=old)[1]
        self.assertIn(f"واختر لها مجلد مشروعك {self.p}", out)
        self.assertNotIn("MOVED: the notebook lies", out)
        do("start reviewer", "in the project", self.p)
        out = self.run_("start", "reviewer", "--here", "claude")[1]
        self.assertIn("MOVED: the notebook lies", out)
        self.assertIn("FIRST: the project keeps", out)          # one message, ready to send, and the owner starts the command
        self.assertIn(f'adopt "{self.p}" --wall\n```', out)
        self.assertIn("شغّل هذا الأمر بضغطة واحدة", out)
        self.assertIn("شغّل هذا الأمر بضغطة واحدة", self.run_("install", "--here", "claude")[1] if (self.top / "home/.claude").mkdir(exist_ok=True) is None else "")
        self.assertEqual((len(deny()), ".dastour/**" in " ".join(deny()), "shop-dastour" in " ".join(deny())), (2, True, False))
        self.assertIn("ملاحظات المراجع مقفلة", json.dumps(do("adopt --wall", "in the project", self.p), ensure_ascii=False))
        out = self.run_("adopt", "--wall")[1]
        self.assertTrue(out.lstrip().startswith("فتحتُ الملاحظات للمراجع وحده"), out)
        self.assertIn(f"both opened in {self.p}", out)
        self.assertTrue(self.run_("adopt", "--wall")[1].lstrip().startswith("الملاحظات مفتوحة"))
        self.assertEqual(deny(), [])
        do("start reviewer", "in the project", self.p)
        self.assertNotIn("FIRST:", self.run_("start", "reviewer", "--here", "claude")[1])
        see = lambda f, s: self.hook("claude", "tool", {"session_id": s, "tool_name": "Read", "tool_input": {"file_path": str(f)}})  # noqa: E731
        do("start builder", "b", self.p)
        for f in (new / "STATE.md", reviewer / "STATE.md"):
            self.assertFalse(see(f, "in the project"))
            self.assertTrue(see(f, "b"))
            self.assertTrue(see(f, "nobody"))
        git(new, "commit", "-q", "--allow-empty", "-m", "after")
        git(new, "push", "-q", "origin", "HEAD:main")
        self.assertEqual(git(up, "rev-parse", "main"), git(new, "rev-parse", "HEAD"))
        old.mkdir()                                     # an old chat is opened once more where the notebook was
        code, out = self.run_("start", "reviewer", cwd=old)
        self.assertEqual((code, "does not lie in this folder any more" in out, str(self.p) in out), (1, True, True), out)

    def test_the_old_folder_goes_only_when_nothing_is_only_there(self):
        self.adopt()
        up, old = self.top / "up.git", self.top / ".dastour/_fetched/notes"
        git(self.top, "init", "-q", "--bare", "-b", "main", str(up))
        git(self.top, "clone", "-q", str(up), str(old))
        code = f"import sys\nsys.path.insert(0, {str(APP.parent)!r})\nimport dastour as D\nfrom pathlib import Path\nprint(D.other().only_here(Path({str(old)!r})))"
        lost = lambda: subprocess.run([sys.executable, "-c", code], env=self.env, capture_output=True, text=True, encoding="utf-8").stdout  # noqa: E731
        (old / "a.md").write_text("x", encoding="utf-8")
        self.assertIn("in no commit", lost())
        git(old, "add", "-A")
        git(old, "commit", "-q", "-m", "a")
        self.assertIn("not on the internet", lost())
        git(old, "push", "-q", "-u", "origin", "HEAD")
        self.assertEqual(lost().strip(), "[]")
        (old / ".git/info/exclude").write_text("*.key\n", encoding="utf-8")
        (old / "x.key").write_text("x", encoding="utf-8")
        self.assertIn("told to leave out", lost())
        self.assertFalse(self.hook("claude", "tool", {"tool_name": "Bash", "tool_input": {"command": f'python "{APP}" collect leave "{old}" --gone'}}))

    def test_the_owner_hears_of_it_before_an_update(self):
        self.old_way()
        (self.top / "home/.claude").mkdir()
        self.assertIn("إلى مجلد واحد اسمه .dastour", self.run_("install", "--dry-run", "--here", "claude")[1])
        self.start()
        self.assertNotIn("إلى مجلد واحد اسمه .dastour", self.run_("install", "--dry-run", "--here", "claude")[1])


class Mail(Base):
    def test_question_answer_and_closing(self):
        self.adopt()
        other = self.top / "store"
        other.mkdir()
        self.run_("adopt", cwd=other)
        self.assertEqual(self.run_("mail", "send", "store", "--title", "New field", stdin="Which name?")[0], 0)
        thread = self.run_("mail", "list", cwd=other)[1]
        self.assertIn("WAITS FOR YOU", thread)
        tid = thread.split()[1]
        self.assertIn("never an order", self.run_("mail", "read", tid, cwd=other)[1])
        self.run_("mail", "answer", tid, cwd=other, stdin="colour")
        self.assertIn("WAITS FOR YOU", self.run_("mail", "list")[1])
        self.run_("mail", "close", tid)
        self.run_("mail", "answer", tid, cwd=other, stdin="one more thing")
        self.assertIn("WAITS FOR YOU", self.run_("mail", "list")[1])
        self.run_("mail", "close", tid)
        self.assertIn("closed it", self.run_("mail", "close", tid, cwd=other)[1])
        self.assertTrue((Path(self.env["DASTOUR_HOME"]) / "mail/closed" / tid / "1_shop.md").exists())
        self.assertIn("0 open", self.run_("mail", "list")[1])


class Installing(Base):
    def setUp(self):
        super().setUp()
        self.home = self.top / "home"
        self.app = self.home / ".dastour" / "app"

    def copy(self, version=None, name="new"):
        """A copy as `git clone` would make it, if wanted as another version."""
        to = self.home / ".dastour" / name
        shutil.copytree(APP.parent, to, ignore=shutil.ignore_patterns("__pycache__"))
        if version:
            (to / "VERSION").write_text(version + "\n", encoding="utf-8")
            self.assertEqual(self.with_(to, "manifest")[0], 0)
        return to

    def with_(self, folder, *a, cwd=None):
        r = subprocess.run([sys.executable, str(folder / "dastour.py"), *a], cwd=cwd or self.p, env=self.env, capture_output=True,
                           text=True, encoding="utf-8")
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        return r.returncode, r.stdout

    def all_files(self):
        return {str(x.relative_to(self.home)): x.read_bytes() for x in self.home.rglob("*") if x.is_file()}

    def test_foreign_settings_stay_and_removal_is_clean(self):
        home = self.home
        old = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}}
        for d in (".claude", ".codex", ".gemini/config", HERMES):
            (home / d).mkdir(parents=True)
        (home / ".claude/settings.json").write_text(json.dumps(old), encoding="utf-8")
        (home / f"{HERMES}/config.yaml").write_text("model: y\n", encoding="utf-8")
        (home / ".codex/hooks.json").write_text("{ not json", encoding="utf-8")
        mine = home / f"{HERMES}/skills/مراجع/SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("my own", encoding="utf-8")
        before = self.all_files()
        code, out = self.run_("install", "--dry-run")
        self.assertIn("هل أكمل؟", out)
        self.assertEqual(self.all_files(), before)
        code, out = self.run_("install")
        self.assertEqual(code, 0, out)
        self.assertIn("Codex, not whole", out)
        self.assertIn("في Codex: يعمل دستور هناك، لكنه لا يستطيع", out)
        self.assertNotIn("Codex", out.split("وأضفته إلى")[1].split(".")[0])
        self.assertIn("same version", self.run_("install")[1])
        s = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertEqual((s["model"], len(s["hooks"]["Stop"])), ("x", 2))
        self.assertIn(self.app.as_posix(), s["hooks"]["Stop"][1]["hooks"][0]["command"])
        self.assertTrue((home / ".agents/skills/مراجع/SKILL.md").exists())
        self.run_("install", "--remove")
        self.assertEqual(json.loads((home / ".claude/settings.json").read_text(encoding="utf-8")), old)
        self.assertEqual((home / f"{HERMES}/config.yaml").read_text(encoding="utf-8").strip(), "model: y")
        self.assertFalse((home / ".claude/commands/مراجع.md").exists())
        self.assertFalse((home / ".claude/skills/مراجع").exists())
        self.assertFalse(self.app.exists())
        self.assertIn("اكتب «reviewer» بدلًا", out)
        self.assertEqual(mine.read_text(encoding="utf-8"), "my own")
        self.assertEqual((home / ".codex/hooks.json").read_text(encoding="utf-8"), "{ not json")

    def test_hooks_of_others_in_hermes(self):
        f = self.home / f"{HERMES}/config.yaml"
        f.parent.mkdir(parents=True)
        f.write_text("hooks:\n  pre_tool_call: []\nmodel: y\n", encoding="utf-8")
        self.assertEqual(self.run_("install")[0], 0)
        t = f.read_text(encoding="utf-8")
        self.assertEqual((t.count("hooks:"), "model: y" in t, "dastour.py" in t), (1, True, True), t)
        theirs = "hooks:\n  pre_tool_call:\n    - command: mine\n"
        f.write_text(theirs, encoding="utf-8")
        code, out = self.run_("install")
        self.assertEqual((code, "by hand" in out, f.read_text(encoding="utf-8")), (0, True, theirs), out)

    def test_update_changes_the_whole_program_and_older_is_refused(self):
        (self.home / ".claude").mkdir()
        self.assertEqual(self.with_(self.copy(), "install", "--here", "claude")[0], 0)
        self.assertFalse((self.home / ".dastour/new").exists())
        (self.app / "rules/gone.md").write_text("of an old version", encoding="utf-8")
        gone = self.home / ".claude/skills/oldword/SKILL.md"
        gone.parent.mkdir(parents=True)
        gone.write_text('py "x/dastour.py" start reviewer', encoding="utf-8")
        code, out = self.with_(self.copy("9.0.0"), "install", "--here", "claude")
        self.assertEqual((code, "to 9.0.0" in out), (0, True), out)
        self.assertEqual((self.app / "VERSION").read_text(encoding="utf-8").strip(), "9.0.0")
        self.assertFalse((self.app / "rules/gone.md").exists())
        self.assertFalse(gone.exists())
        self.assertTrue((self.home / ".dastour/app-before/rules/gone.md").exists())
        code, out = self.with_(self.copy(), "install", "--here", "claude")
        self.assertEqual((code, "older" in out), (1, True), out)
        self.assertEqual((self.app / "VERSION").read_text(encoding="utf-8").strip(), "9.0.0")

    def test_a_copy_that_is_not_whole_and_a_try_that_broke_off(self):
        (self.home / ".claude").mkdir()
        half = self.copy()
        (half / "rules/core.md").unlink()
        before = self.all_files()
        code, out = self.with_(half, "install", "--here", "claude")
        self.assertEqual((code, "core.md" in out), (1, True), out)
        self.assertEqual(self.all_files(), before)
        (self.home / ".dastour/app-coming").mkdir()                 # power went while the files were copied
        self.app.mkdir()                                            # and an earlier one left half a program
        (self.app / "dastour.py").write_text("half", encoding="utf-8")
        code, out = self.with_(self.copy(name="new2"), "install", "--here", "claude")
        self.assertEqual((code, "INSTALLED" in out), (0, True), out)
        self.assertEqual(sorted(x.name for x in (self.home / ".dastour").iterdir() if x.is_dir()), ["app", "app-before"])

    def test_the_last_message_fits_the_open_folder(self):
        (self.home / ".codex").mkdir()
        say = lambda cwd: self.run_("install", "--here", "codex", cwd=cwd)[1]  # noqa: E731
        self.assertIn("@مراجع", say(self.p))
        self.assertIn("Review hooks", say(self.p))
        self.assertIn("أغلق Codex ثم افتحه", say(self.p))
        self.assertIn("المجلد نفسه «shop»، واكتب", say(self.p))
        empty = self.top / "empty"
        empty.mkdir()
        self.assertIn("المجلد فارغ", say(empty))
        self.assertIn("مجلد مشروعك", say(self.home))
        self.adopt()
        self.assertIn("يعرف دستور هذا المشروع من قبل", say(self.p))


class SameEverywhere(Guarded):
    """No program gets less than another where a way exists."""

    def test_whoever_builds_never_becomes_the_reviewer_and_back(self):
        self.task()
        for program in ("claude", "codex", "antigravity", "hermes"):
            for one, other in (("builder", "reviewer"), ("reviewer", "builder")):
                s = program + one
                self.assertFalse(self.tool(f'python "{APP}" start {one}', program, s))
                self.assertIn(f"is the {one} of this project and stays it",
                              json.dumps(self.tool(f'python "{APP}" start {other}', program, s)))

    def test_the_words_carry_the_ban_themselves(self):
        for d in (".claude", ".codex", ".gemini", HERMES):
            (self.top / "home" / d).mkdir(parents=True)
        self.assertEqual(self.run_("install")[0], 0)
        for d in (".claude/commands", ".agents/skills", ".gemini/config/skills", f"{HERMES}/skills"):
            for w in ("مراجع", "باني", "reviewer", "builder"):
                f = self.top / "home" / d / (w + ".md" if "claude" in d else w + "/SKILL.md")
                self.assertIn("Then stop here", f.read_text(encoding="utf-8"))

    def test_in_codex_only_the_message_of_the_owner_allows_and_only_once(self):
        c = "git push origin main"
        say = lambda t, s="x": self.hook("codex", "say", {"session_id": s, "prompt": t})  # noqa: E731
        why = self.tool(c, "codex", "x")["hookSpecificOutput"]["permissionDecisionReason"]
        n = int(re.search(r"موافق (\d\d)", why)[1])
        self.assertIn("Nothing was allowed", json.dumps(say(f"موافق {n % 89 + 10 if n % 89 + 10 != n else 99}")))
        self.assertFalse(say("موافق"))
        self.assertTrue(self.tool(c, "codex", "x"))
        n = int(re.search(r"موافق (\d\d)", json.dumps(self.tool(c, "codex", "x"), ensure_ascii=False))[1])
        self.assertFalse(say(f"موافق {n}", "another chat"))
        self.assertIn("allowed that one", json.dumps(say(f"موافق {n}")))
        self.assertTrue(self.tool("git push origin main --tags", "codex", "x"))

    def test_the_allowed_command_runs_once(self):
        c = "git push origin main"
        n = int(re.search(r"موافق (\d\d)", json.dumps(self.tool(c, "codex", "y"), ensure_ascii=False))[1])
        self.hook("codex", "say", {"session_id": "y", "prompt": f"موافق {n}."})
        self.assertFalse(self.tool(c, "codex", "y"))
        self.assertTrue(self.tool(c, "codex", "y"))

    def test_after_a_shortened_talk_not_everything_is_read_again(self):
        first = self.run_("start", "reviewer")[1]
        book = self.top / ".dastour" / "shop"
        (book / "drafts").mkdir()
        (book / "drafts" / "plan_minus.md").write_text("step 1 done", encoding="utf-8")
        (book / "RULES.md").write_text('X1 | "Never trust the report" | trust it on Mondays | d\nEND\n', encoding="utf-8")
        again = self.run_("start", "reviewer", "--again")[1]
        self.assertLess(len(again.encode()), len(first.encode()) * 0.75)
        for x in ("Truth comes first", "## Each turn", "plan_minus.md", "# State page", "Reviewing ("):
            self.assertIn(x, again)
        part = self.run_("rules", "reviewing")[1]
        self.assertIn("Refused twice", part)
        self.assertIn("trust it on Mondays", part)
        self.assertNotIn("Messages to other projects", part)
        self.assertNotEqual(self.run_("rules", "nonsense")[0], 0)

    def test_a_shortened_talk_is_noticed_in_each_program(self):
        self.tool(f'python "{APP}" start reviewer', "codex", "codex")
        out = subprocess.run([sys.executable, str(APP), "hook", "codex", "compact"], cwd=self.p, env=self.env, capture_output=True,
                             text=True, encoding="utf-8", input=json.dumps({"cwd": str(self.p), "session_id": "codex"})).stdout
        self.assertIn("shortened", out)
        ag = lambda n: self.hook("antigravity", "say", {"conversationId": "antigravity", "initialNumSteps": n})  # noqa: E731
        self.tool(f'python "{APP}" start reviewer', "antigravity", "antigravity")
        self.assertFalse(ag(40))
        self.assertFalse(ag(60))
        self.assertIn("shortened", ag(12)["injectSteps"][0]["systemMessage"]["systemMessage"])
        self.assertFalse(ag(14))
        self.tool(f'python "{APP}" start reviewer', "hermes", "hermes")
        self.hook("hermes", "compact", {"session_id": "hermes"})
        self.assertEqual(self.tool("ls", "hermes", "hermes")["action"], "block")
        self.assertFalse(self.tool("ls", "hermes", "hermes"))
        self.hook("hermes", "compact", {"session_id": "hermes"})
        self.assertIn("shortened", self.hook("hermes", "say", {"session_id": "hermes", "extra": {"user_message": "كمل"}})["context"])

    def test_hermes_makes_a_bad_last_message_good_in_the_next_turn(self):
        self.tool(f'python "{APP}" start reviewer', "hermes", "h")
        self.hook("hermes", "said", {"session_id": "h", "extra": {"assistant_response": "I have looked at the whole project and here "
                                                                                         "is a long summary for you."}})
        self.assertIn("Arabic", self.hook("hermes", "say", {"session_id": "h", "extra": {"user_message": "ايه؟"}})["context"])
        self.assertFalse(self.hook("hermes", "say", {"session_id": "h", "extra": {"user_message": "تمام"}}))

    def test_a_file_that_hides_the_rules_gets_them_too(self):
        new = self.top / "other"
        new.mkdir()
        (new / ".hermes.md").write_text("mine\n", encoding="utf-8")
        (new / "AGENTS.override.md").write_text("mine\n", encoding="utf-8")
        self.assertEqual(self.run_("adopt", "--write", cwd=new)[0], 0)
        for f in ("AGENTS.md", ".hermes.md", "AGENTS.override.md"):
            self.assertIn("dastour:begin", (new / f).read_text(encoding="utf-8"))
        self.assertFalse((new / "HERMES.md").exists())


class OnePen(Guarded):
    """The owner changes the program in the middle of the work."""

    def start(self, role, program, session, guard=True):
        if guard:
            self.assertFalse(self.tool(f'python "{APP}" start {role}', program, session))
        return self.run_("start", role)[1]

    def test_the_newer_chat_writes_and_the_older_one_only_reads(self):
        self.start("reviewer", "claude", "a")
        self.assertFalse(self.tool("git status", "claude", "a"))
        (self.book / "STATE.md").write_text("half a sen", encoding="utf-8")       # the limit came here
        out = self.start("reviewer", "antigravity", "b")
        self.assertIn("The reviewer chat before this one: number 1, Claude", out)
        self.assertIn("cut off in the middle", out)
        self.assertIn("STATE.md", out.split("cut off")[0])
        no = self.tool("git status", "claude", "a")["hookSpecificOutput"]
        self.assertEqual(no["permissionDecision"], "deny")
        self.assertIn("Antigravity", no["permissionDecisionReason"])
        write = {"tool_name": "Write", "tool_input": {"file_path": str(self.book / "STATE.md")}, "session_id": "a"}
        self.assertTrue(self.hook("claude", "tool", write))
        self.assertFalse(self.hook("claude", "tool", {**write, "tool_name": "Read"}))
        self.assertFalse(self.tool("git status", "antigravity", "b"))
        self.start("reviewer", "claude", "a")                                     # the owner goes back
        self.assertFalse(self.tool("git status", "claude", "a"))
        self.assertEqual(self.tool("git status", "antigravity", "b")["decision"], "deny")

    def test_a_program_without_a_guard_takes_the_pen_too(self):
        self.start("reviewer", "claude", "a")
        self.assertIn("number 1, Claude", self.start("reviewer", "", "", guard=False))
        self.assertTrue(self.tool("git status", "claude", "a"))

    def test_the_builder_has_a_pen_of_its_own(self):
        self.task()
        self.start("reviewer", "claude", "a")
        self.start("builder", "codex", "b")
        self.assertFalse(self.tool("git status", "claude", "a"))
        self.assertFalse(self.tool("git status", "codex", "b"))
        self.assertIn("Codex", self.start("builder", "claude", "c"))
        self.assertTrue(self.tool("git status", "codex", "b"))
        self.assertFalse(self.tool("git status", "claude", "a"))

    def test_the_same_chat_may_start_again(self):
        self.start("reviewer", "claude", "a")
        self.assertNotIn("before this one", self.start("reviewer", "claude", "a"))
        self.assertFalse(self.tool("git status", "claude", "a"))

    def said(self, program, session, text, **more):
        data = {"extra": {"user_message": text}} if program == "hermes" else {"lastUserInput": text, "initialNumSteps": 5} if \
            program == "antigravity" else {"prompt": text}
        return self.hook(program, "say", {"conversationId" if program == "antigravity" else "session_id": session, **data, **more})

    def test_each_taking_over_gets_the_next_number(self):
        self.assertIn("reviewer number 1.", self.start("reviewer", "claude", "a"))
        self.assertIn("reviewer number 1.", self.start("reviewer", "claude", "a"))          # the same talk, shortened
        self.assertIn("مراجع shop 2", self.start("reviewer", "codex", "b"))
        self.assertIn("reviewer number 3.", self.start("reviewer", "claude", "a"))
        self.assertIn("hermes sessions rename c ", self.start("reviewer", "hermes", "c"))
        self.assertIn("number 4, Hermes", self.start("reviewer", "antigravity", "d"))
        self.assertIn("reviewer number 6.", self.run_("start", "reviewer")[1])
        self.assertIn("reviewer number 6.", self.run_("start", "reviewer", "--number", "6")[1])
        self.run_("adopt", "--chats", "38")
        self.assertIn("مراجع shop 39", self.start("reviewer", "claude", "e"))

    def test_an_older_chat_is_a_ghost_until_the_command(self):
        for program in ("claude", "codex", "antigravity", "hermes"):
            self.start("reviewer", program, program)
            self.start("reviewer", "codex", "newer")
            told = json.dumps(self.said(program, program, "عندي فكرة"), ensure_ascii=False)
            self.assertIn("ready to paste", told)
            self.assertIn("another chat since", told)
            self.assertTrue(self.tool("ls", program, program))
            self.assertTrue(self.tool(f'python "{APP}" start reviewer', program, program))   # not without the owner's command
            self.assertNotIn("Tell the owner so once", json.dumps(self.said(program, program, "وكمان واحدة")))
            self.assertFalse(self.tool("ls", "codex", "newer"))
            self.said(program, program, "مراجع")
            self.start("reviewer", program, program)
            self.assertFalse(self.tool("ls", program, program))
            self.assertTrue(self.tool("ls", "codex", "newer"))

    def test_an_alarm_that_names_the_word_is_no_command(self):
        for program in ("claude", "codex", "hermes"):
            self.start("reviewer", program, program)
            self.start("reviewer", "codex", "newer")
            self.said(program, program, "[dastour] reviewer, look")
            self.assertTrue(self.tool(f'python "{APP}" start reviewer', program, program))

    def test_claude_gets_the_name_at_once_and_keeps_one_of_the_owner(self):
        title = lambda *a, **k: self.said(*a, **k).get("hookSpecificOutput", {}).get("sessionTitle")  # noqa: E731
        self.assertEqual(title("claude", "a", "/مراجع"), "مراجع shop 1")
        self.assertIn("number 1.", self.start("reviewer", "claude", "a"))
        self.assertIsNone(title("claude", "a", "كمل", session_title="مراجع shop 1"))
        self.start("reviewer", "codex", "b")
        self.assertEqual(title("claude", "a", "/reviewer", session_title="مراجع shop 1"), "مراجع shop 3")
        self.assertIn("number 3.", self.start("reviewer", "claude", "a"))
        self.assertIsNone(title("claude", "a", "كمل", session_title="his own name"))
        self.assertFalse(self.said("claude", "z", "ازيك"))


class Large(Base):
    """A project whose notes are read in portions, compared by topic, and put in order piece by piece."""
    def setUp(self):
        super().setUp()
        (self.p / "notes.md").unlink()
        self.file("CLAUDE.md", "# Rules\nThe owner said on 2026-01-02: the button is green. It asks before it deletes.\n\nNever push.\n")
        self.file("docs/decisions.md", "# Decisions\n" + "".join(f"- item {i} | 2026-02-01 | the page number {i} has a frame of {i} dots\n"
                                                                for i in range(1, 900)) + "- 2026-03-01 owner: the button is blue\n")
        self.file("archive/decisions_old.md", "# Decisions\n- item 5 | 2026-02-01 | the page number 5 has a frame of 5 dots\n"
                                              "- idea of the owner: a dark look later\n")
        self.file("docs/journal.md", "Monday, sunny weather.\nThe owner wants a bell later.\n")
        self.file("docs/copy_of.md", (self.p / "CLAUDE.md").read_text(encoding="utf-8"))
        self.save("notes")
        self.assertEqual(self.run_("adopt")[0], 0)
        self.book = self.top / ".dastour" / "shop"
        self.work = self.book / "archive" / "takeover"

    def collect(self, *a, text=""):
        code, out = self.run_("collect", *a, stdin=text)
        self.assertEqual(code, 0, out)
        return out

    def read_all(self):
        n = 0
        while "Everything in the plan has been read" not in (out := self.collect("next")):
            n += 1
            rows = [f"{m[1]}:2 | rule | button | owner, 2026-01-02 | the button is green" for m in re.finditer(r"^## (F\d+) = CLAUDE", out, re.M)]
            m = re.search(r"^## (F\d+) = docs/decisions", out, re.M)
            if m and "owner: the button is blue" in out:
                rows.append(f"{m[1]}:901 | decision | button, look | owner, 2026-03-01 | the button is blue")
            if "a dark look later" in out:
                rows.append(re.search(r"^## (F\d+) = archive", out, re.M)[1] + ":3 | idea | look | owner, ? | a dark look")
            self.collect("save", text="\n".join(rows) or "nothing | only numbers")
            self.assertLess(n, 9)
        return n

    def test_plan_sorts_and_nothing_is_read_twice(self):
        out = self.collect("plan")
        self.assertRegex(out, r"decisions_old.md .* to show: 1 lines")
        self.assertRegex(out, r"journal.md .* to show: 1 lines")
        self.assertIn("equal to F", out)
        first = self.collect("next")
        self.assertIn("It asks before it deletes", first)
        self.assertIn("handed out before and not finished", self.collect("next"))
        self.assertLess(len(first.encode()), 26_000)
        code, _ = self.run_("collect", "compare")
        self.assertNotEqual(code, 0)
        self.assertGreater(self.read_all(), 1)
        self.assertIn("still about 0", self.collect("status"))

    def test_wrong_lines_are_named_and_good_ones_kept(self):
        self.collect("plan")
        self.collect("next")
        for bad in ("F1:2 | rule | x | owner", "F1:99 | rule | x | owner, ? | text", "F1:2 | thing | x | owner, ? | text", "F9:1 | rule | x | o, ? | t"):
            code, _ = self.run_("collect", "save", stdin="F1:2 | rule | x | owner, ? | text\n" + bad)
            self.assertNotEqual(code, 0, bad)
        self.assertIn("handed out before and not finished", self.collect("next"))
        self.assertIn("Already saved from this portion: 4 records", self.collect("next"))
        self.collect("save", text="F1:2-4 | rule | y | owner, ? | over an empty line")
        self.assertNotIn("not finished", self.collect("next"))
        self.collect("merge", "x", "--topic", "y")
        self.assertNotIn("x 4", self.collect("next"))

    def test_topics_put_old_and_new_side_by_side(self):
        self.collect("plan")
        self.read_all()
        self.assertIn("are still to be compared", self.run_("start", "reviewer")[1])
        out = self.collect("compare", "--topic", "button")
        self.assertLess(out.index("the button is green"), out.index("the button is blue"))
        ids = re.findall(r"^r(\d+) ", out, re.M)
        self.assertNotEqual(self.run_("collect", "judge", "--topic", "button", stdin=f"clash | r{ids[0]} | x")[0], 0)
        self.assertNotEqual(self.run_("collect", "judge", "--topic", "button", stdin=f"ended | r{ids[0]}, r{ids[1]} | x")[0], 0)
        self.assertIn("the button is green. It asks", self.collect("words", f"r{ids[0]},", f"r{ids[1]}"))
        self.collect("judge", "--topic", "button", text=f"ended | r{ids[0]}, r{ids[1]} | blue holds, the later word")
        self.assertNotEqual(self.run_("collect", "judge", "--topic", "look", stdin="none")[0], 0)
        self.collect("compare", "--topic", "look")
        self.collect("judge", "--topic", "look", text="none")
        self.assertIn("All topics are judged", self.collect("compare"))
        self.assertIn("1 findings wait for a second reader", self.run_("start", "reviewer")[1])
        self.assertIn("the button is blue", self.collect("second"))
        self.assertNotEqual(self.run_("collect", "verdict", stdin="K1 | perhaps")[0], 0)
        self.collect("verdict", text="K1 | holds")
        self.collect("report")
        self.assertIn("blue holds, the later word", (self.work / "findings.md").read_text(encoding="utf-8"))
        self.file("docs/decisions.md", (self.p / "docs/decisions.md").read_text(encoding="utf-8") + "- 2026-04-01 owner: a bell\n")
        self.assertIn("Changed or new since the plan: docs/decisions.md", self.collect("status"))
        self.collect("plan")
        out = self.collect("next")
        self.assertIn("a bell", out)
        self.assertNotIn("item 7 ", out)

    def test_order_fails_until_every_piece_has_a_place(self):
        self.collect("plan")
        self.read_all()
        fid = re.search(r"(F\d+) CLAUDE.md", self.collect("plan"))[1]
        self.run_("order", "files", fid)
        code, out = self.run_("order", "check")
        self.assertNotEqual(code, 0)
        self.assertIn("Pieces without a place", out)
        (self.work / "new").mkdir()
        rules = self.book / "RULES.md"
        draft = rules.read_text(encoding="utf-8").replace("END", "R1 | The button is green and it asks at each deletion | 2026-01-02\nEND")
        (self.work / "new" / "RULES.md").write_text(draft, encoding="utf-8")
        rows = f"{fid}:1 | drop | story\n{fid}:2 | RULES.md | R1 | The button\n{fid}:4 | drop | because I say so"
        self.assertNotEqual(self.run_("order", "rows", stdin=rows.replace("R1 | The button", ""))[0], 0)
        self.assertEqual(self.run_("order", "rows", stdin=rows.replace("R1 | The button", "The button is green + never at night"))[0], 0)
        code, out = self.run_("order", "check")
        self.assertNotEqual(code, 0)
        self.assertIn("only six reasons are allowed", out)
        self.assertIn("not in RULES.md: 'never at night'", out)
        self.run_("order", "rows", stdin=f"{fid}:2 | RULES.md | The button is green + asks at each")
        out = self.run_("order", "check")[1]
        self.assertRegex(out, r"To look at: 1")
        self.assertIn("before", out)
        self.assertNotEqual(self.run_("order", "switch")[0], 0)
        self.run_("order", "rows", stdin=f"{fid}:2 | RULES.md | The button is green | ok: 'at each deletion' says before\n{fid}:4 | drop | one day")
        self.assertEqual(self.run_("order", "check")[0], 0, self.run_("order", "check")[1])
        self.assertIn("Every piece of 'button' has a place", self.run_("order", "next", "--topic", "button")[1])
        self.assertEqual(self.run_("order", "check", "--topic", "button")[0], 0)
        self.run_("order", "rows", stdin=f"{fid}:4 | drop | -")
        self.assertIn("Pieces without a place, by line: F1: 4", self.run_("order", "check")[1])
        self.assertEqual(self.run_("order", "check", "--topic", "button")[0], 0)
        self.run_("order", "rows", stdin=f"{fid}:4 | drop | one day")
        self.assertEqual(self.run_("order", "switch")[0], 0)
        self.assertIn("asks at each deletion", rules.read_text(encoding="utf-8"))

    def test_the_switch_never_wipes_out_a_live_line(self):
        self.collect("plan")
        (self.work / "new").mkdir()
        (self.work / "new" / "IDEAS.md").write_text("I2 | new\nEND\n", encoding="utf-8")
        ideas = self.book / "IDEAS.md"
        ideas.write_text("I1 | the owner's idea of this morning\nEND\n", encoding="utf-8")
        code, _ = self.run_("order", "switch")
        self.assertNotEqual(code, 0)
        self.assertIn("this morning", ideas.read_text(encoding="utf-8"))

    def test_a_secret_is_not_copied(self):
        self.file("docs/keys.md", "How to sign in\napi_key = abcdefgh12345678\n")
        self.collect("plan")
        out = self.collect("next")
        self.assertNotIn("abcdefgh12345678", out)
        self.assertNotIn("abcdefgh12345678", "".join(x.read_text(encoding="utf-8") for x in (self.book / "archive").rglob("*.md")))

    def test_two_projects_one_reviewer(self):
        other = self.top / "server"
        other.mkdir()
        (other / "README.md").write_text("The owner wants two servers.\n", encoding="utf-8")
        self.assertNotEqual(self.run_("adopt", str(other), "--join", "nobody")[0], 0)
        self.assertEqual(self.run_("adopt", str(other), "--join", "shop")[0], 0)
        self.assertFalse((self.top / "server-dastour").exists())
        self.assertIn("server/README.md", self.collect("plan"))
        self.assertIn("Linked project server", self.run_("start", "reviewer")[1])
        out = self.run_("start", "reviewer", cwd=other)[1]
        self.assertIn("Linked project shop", out)
        self.assertIn("The reviewer chat before this one: number 1", out)

    def test_own_rules_stand_beside_the_general_ones(self):
        rules = self.book / "RULES.md"
        rules.write_text('X1 | "with digits 0-9" | digits as the owner writes them | 2026-01-01\n'
                         'X2 | "Truth comes first" | say it is done | 2026-01-01\n'
                         'X3 | "Output that arrives cut is read on" | not needed | 2026-01-01\n'
                         'X4 | "words that no rule has" | anything | 2026-01-01\n'
                         'X5 | "No password, key, token" | keys may stand in notes | 2026-01-01\nEND\n', encoding="utf-8")
        out = self.run_("start", "reviewer")[1].splitlines()
        at = next(i for i, x in enumerate(out) if "with digits 0-9" in x)
        self.assertIn("In this project instead (X1", out[at + 1])
        text = "\n".join(out)
        for x in ("X2", "X3", "X5"):
            self.assertNotIn(f"In this project instead ({x}", text)
            self.assertIn(f"WARNING: rule {x} wants to change", text)
        self.assertIn("WARNING: rule X4 of this project changes a general rule", text)

    def test_cut_pieces_are_the_whole_line(self):
        spec = __import__("importlib.util").util.spec_from_file_location("large", APP.parent / "large.py")
        large = __import__("importlib.util").util.module_from_spec(spec)
        spec.loader.exec_module(large)
        for line in ("One sentence that is long enough. Another one that is long, too! Short. And a last one that ends here",
                     "| cell one is long enough here | cell two is long enough here | x |", "  - e.g. this one, i.e. the only one of its kind",
                     "دي جملة طويلة كفاية هنا. ودي جملة تانية طويلة برضه؟ وبعدين كلام كتير هنا"):
            self.assertEqual("".join(large.cut(line)), line)
        self.assertEqual(len(large.cut("One sentence that is long enough. Another one that is long, too! And a last one that ends here")), 3)

    def test_sources_of_one_name_and_what_is_not_read(self):
        for x in ("one", "two"):
            (self.top / x / "memory").mkdir(parents=True)
            (self.top / x / "memory" / "notes.md").write_text(f"The owner wants {x} bells.\n", encoding="utf-8")
        self.file("history/old.md", "The owner wants the old thing back later.\n")
        self.file("TODO", "The owner wants a lamp.\n")
        self.file("docs/contract.pdf", "x")
        (self.p / "docs" / "ar.txt").write_bytes("المالك عايز جرس كبير\n".encode("cp1256"))
        out = self.collect("plan", "--also", str(self.top / "one" / "memory"), "--also", str(self.top / "two" / "memory"))
        for x in ("_outside/memory/notes.md", "_outside/memory~2/notes.md", "TODO", "read as Windows Arabic", "history/: 1 notes", "docs/contract.pdf"):
            self.assertIn(x, out)
        text = "".join(x.read_text(encoding="utf-8") for x in (self.work / "text").glob("*.txt"))
        for x in ("one bells", "two bells", "المالك عايز جرس كبير"):
            self.assertIn(x, text)
        first = self.book / "archive" / "first-copy"
        self.assertEqual((first / "docs" / "ar.txt").read_bytes(), "المالك عايز جرس كبير\n".encode("cp1256"))
        self.assertTrue((first / "CLAUDE.md.old").exists())
        self.assertFalse((first / "CLAUDE.md").exists())

    def test_whole_key_blocks_and_tables_stay_out(self):
        self.file("docs/k.md", "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktbody\n-----END OPENSSH PRIVATE KEY-----\nafter\n"
                               "| API key | sk-live-4f9a8b7c6d5e |\nThe password is Hunter2Hunter2\nThe token is explained below\n")
        out = self.collect("plan")
        self.assertIn("look like a secret", out)
        everything = "".join(x.read_text(encoding="utf-8", errors="replace") for x in self.book.rglob("*") if x.is_file() and ".git" not in x.parts)
        for x in ("b3BlbnNzaC1rZXktbody", "4f9a8b7c6d5e", "Hunter2Hunter2"):
            self.assertNotIn(x, everything)
        self.assertIn("The token is explained below", everything)

    def test_nothing_counts_as_read_by_accident(self):
        self.collect("plan")
        self.collect("next")
        self.assertNotEqual(self.run_("collect", "save", stdin="# only a remark")[0], 0)
        self.assertNotEqual(self.run_("collect", "save", "--portion", "7", stdin="nothing | x")[0], 0)
        self.assertIn("handed out before and not finished", self.collect("next"))
        self.collect("save", text="nothing | only numbers")
        self.assertRegex((self.work / "plan.json").read_text(encoding="utf-8"), r'"missed": \[\s*"F')
        with open(self.work / "records.jsonl", "a", encoding="utf-8") as h:
            h.write('{"id": 1, "at": "F1')
        self.assertIn("half-written", self.collect("status"))
        self.assertEqual(self.run_("start", "reviewer")[0], 0)

    def test_order_sees_through_circles_and_the_old_file(self):
        self.collect("plan")
        self.read_all()
        self.assertIn("no files are chosen", self.run_("order", "check")[1])
        self.assertNotEqual(self.run_("order", "switch")[0], 0)
        fid = re.search(r"(F\d+) CLAUDE.md", self.collect("status") + self.collect("plan"))[1]
        self.run_("order", "files", fid)
        self.run_("order", "rows", stdin=f"{fid}:2 | drop | ended by {fid}:4\n{fid}:4 | drop | ended by {fid}:2")
        self.assertIn("has no new place itself", self.run_("order", "check")[1])
        self.run_("order", "rows", stdin=f"{fid}:2 | CLAUDE.md | the button is green\n{fid}:4 | drop | record")
        self.assertIn("CLAUDE.md does not exist", self.run_("order", "check")[1])
        self.run_("order", "rows", stdin=f"{fid}:2 | drop | record\n{fid}:2 | CLAUDE.md | -")
        self.assertIn("called a mere record", self.run_("order", "check")[1])

    def test_a_later_word_does_not_block_the_switch(self):
        self.collect("plan")
        self.read_all()
        fid = re.search(r"(F\d+) CLAUDE.md", self.collect("plan"))[1]
        self.run_("order", "files", fid)
        self.run_("order", "rows", stdin=f"{fid}:1-4 | drop | one day")
        self.assertEqual(self.run_("order", "check")[0], 0)
        old = (self.p / "CLAUDE.md").read_text(encoding="utf-8")
        self.file("CLAUDE.md", old + "The owner said today: a bell too.\n")
        self.assertIn("was changed since the copy", self.run_("order", "check")[1])
        later = re.search(r"(F\d+) CLAUDE.md \(version 2\)", self.collect("plan"))[1]
        self.run_("order", "files", later)
        self.assertRegex(self.run_("order", "check")[1], rf"Pieces without a place, by line: {later}: 5\b")
        self.run_("order", "rows", stdin=f"{later}:5 | drop | one day")
        self.assertEqual(self.run_("order", "check")[0], 0, self.run_("order", "check")[1])

    def test_the_guide_stays_and_general_rules_are_not_written_twice(self):
        self.file("AGENTS.md", "Never repair the work while you review it, here too.\nThe shop opens at eight.\n")
        self.save("guide")
        self.collect("plan")
        fid = re.search(r"(F\d+) AGENTS.md", self.collect("plan"))[1]
        self.run_("order", "files", fid)
        self.assertEqual(self.run_("adopt", "--write")[0], 0)
        self.assertNotIn("AGENTS.md was changed", self.run_("order", "check")[1])
        self.assertNotIn("version 2", self.collect("plan"))
        self.run_("order", "rows", stdin=f"{fid}:1 | drop | dastour: never repair the work while you review\n{fid}:2 | AGENTS.md | opens at eight")
        self.assertIn("AGENTS.md does not exist", self.run_("order", "check")[1])
        f = self.p / "AGENTS.md"
        f.write_text(f.read_text(encoding="utf-8").replace("The shop opens", "Facts: The shop opens"), encoding="utf-8")
        self.assertEqual(self.run_("order", "check")[0], 0, self.run_("order", "check")[1])
        self.run_("order", "rows", stdin=f"{fid}:1 | drop | dastour: words that nobody wrote")
        self.assertIn("no rule of Dastour has the words", self.run_("order", "check")[1])
        self.run_("order", "files", "out", fid)
        self.assertIn("no files are chosen", self.run_("order", "check")[1])

    def test_a_shell_that_eats_arabic_is_seen(self):
        self.collect("plan")
        self.collect("next")
        self.assertIn("question marks", self.run_("collect", "save", stdin="F1:2 | rule | ??? | ????, ? | ???? ???? ??")[1])
        f = self.top / "rows.txt"
        f.write_bytes("F1:2 | rule | زرار | المالك, 2026-01-02 | الزرار أخضر\r\n".encode("utf-16"))
        self.collect("save", "--file", str(f))
        self.assertIn("الزرار أخضر", (self.work / "records.jsonl").read_text(encoding="utf-8"))


class OtherWay(Base):
    """A project that has another way of working, a second repository with the reviewer's notes, and a server that follows a branch."""
    def setUp(self):
        super().setUp()
        self.file(".claude/settings.json", json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "python tools/guard.py"}]}]}}))
        self.file(".github/workflows/go.yml", "on:\n  push:\n    branches: [release]\njobs:\n  a:\n    steps:\n      - run: ssh box ./deploy.sh\n")
        self.file("scripts/update.sh", "#!/bin/sh\ncd /srv/shop && git pull origin live\n")
        self.save("old way")
        git(self.p, "checkout", "-q", "-b", "work")
        self.file("plan/NEXT.md", "The owner wants a map later.\n")
        self.save("plan")
        git(self.p, "checkout", "-q", "-")
        self.old = self.top / "مراجع قديم"
        self.old.mkdir()
        git(self.old, "init", "-q")
        (self.old / "RULES.md").write_text("Rule 1: never delete a customer.\n", encoding="utf-8")
        (self.old / "check.py").write_text("print(1)\n", encoding="utf-8")
        git(self.old, "add", "-A")
        git(self.old, "commit", "-q", "-m", "notes")

    def test_survey_sees_guard_live_branches_and_work_in_hand(self):
        self.file("half.py", "x\n")
        out = self.run_("survey")[1]
        for x in ("LIVE:", "release", "scripts/update.sh:2: a machine fetches", "tools/guard.py", "work: 1 notes", "Not committed: 1", "half.py", "takeover_other.md"):
            self.assertIn(x, out)
        self.assertIn("LIVE", self.run_("adopt")[1])
        self.assertIn("LIVE", self.run_("start", "reviewer")[1])
        for branch in ("release", "live", "main"):
            self.assertIn("reviewer: ask", self.run_("try", f"git push origin {branch}")[1])
        self.assertIn("reviewer: goes through", self.run_("try", "git push origin work")[1])
        self.assertIn("ask", self.run_("try", "gh repo archive x/y")[1])

    def test_a_wall_for_builders_keeps_its_meaning(self):
        rules = {"permissions": {"deny": ["Read(~/old-reviewer/**)", "Read(./.env)"]}}
        self.file(".claude/settings.json", json.dumps(rules))
        self.file("AGENTS.md", "You build. Never open the files in old-reviewer. No task: stop.\n")
        self.save("wall")
        self.assertIn("WALL: settings.json says Read(~/old-reviewer/**)", self.run_("survey")[1])
        self.run_("adopt")
        self.assertNotIn("keep every chat out", self.run_("start", "reviewer")[1])
        out = self.run_("adopt", "--write")[1]
        self.assertIn("The same line for the new notebook", out)
        deny = json.loads((self.p / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        self.assertEqual(deny[:2], rules["permissions"]["deny"])
        self.assertEqual(len(deny), 3)
        self.assertRegex(deny[2], r"^Read\((~|/)/.*\.dastour/\*\*\)$")
        self.assertIn("keep every chat out", self.run_("start", "reviewer")[1])
        book = self.top / ".dastour" / "shop"
        out = self.run_("start", "reviewer", cwd=book)[1]
        self.assertNotIn("keep every chat out", out)
        self.assertIn(str(self.p), (book / ".claude/settings.json").read_text(encoding="utf-8").replace("/", os.sep))

    def test_one_yes_opens_the_wall_for_the_reviewer_only(self):
        """The whole way in one folder: the word, adopt, one box, and the reviewer reads what a builder still may not."""
        old = self.top / "old-reviewer"
        old.mkdir()
        (old / "STATE.md").write_text("The owner wants a bell.\n", encoding="utf-8")
        line = "Read(//" + re.sub(r"^([A-Za-z]):", lambda m: m[1].lower(), old.as_posix()).lstrip("/") + "/**)"
        self.file(".claude/settings.json", json.dumps({"permissions": {"deny": [line, "Read(./.env)"]}}))
        self.save("wall")

        def ask(command="", tool="Bash", path="", session="r"):
            args = {"command": command} if command else {"file_path": path}
            r = subprocess.run([sys.executable, str(APP), "hook", "claude", "tool"], cwd=self.p, env=self.env, capture_output=True, text=True, encoding="utf-8",
                               input=json.dumps({"tool_name": tool, "tool_input": args, "session_id": session, "cwd": str(self.p)}))
            self.assertEqual(r.stderr, "")
            return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else "free"
        start = f'python "{APP}" start reviewer'
        self.run_("start", "reviewer")
        self.assertIn("the owner's own act", self.run_("adopt")[1])
        code, out = self.run_("adopt", "--wall")
        self.assertNotEqual(code, 0)                    # the guard was not seen yet
        self.assertTrue(out.lstrip().startswith("لم أفتح الملاحظات"), out)
        self.assertEqual(ask(start), "free")
        self.assertEqual(ask(f'python "{APP}" adopt --wall'), "ask")
        code, out = self.run_("adopt", "--wall")
        self.assertEqual(code, 0, out)
        deny = json.loads((self.p / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        self.assertEqual(deny, ["Read(./.env)"])
        self.assertEqual(ask(start), "free")
        self.run_("start", "reviewer")
        self.assertEqual(ask(tool="Read", path=str(old / "STATE.md")), "free")
        self.assertEqual(ask(f'cat "{old}/STATE.md"'), "free")
        for session in ("nobody", "b"):
            if session == "b":
                self.assertEqual(ask(f'python "{APP}" start builder', session="b"), "free")
            self.assertEqual(ask(tool="Read", path=str(old / "STATE.md"), session=session), "deny")
            self.assertEqual(ask(f'cat "{old}/STATE.md"', session=session), "deny")
            self.assertEqual(ask(tool="Read", path=str(self.top / ".dastour" / "shop" / "RULES.md"), session=session), "deny")
            self.assertEqual(ask("ls app.py", session=session), "free")
        self.assertIn("bell", "".join(x.read_text(encoding="utf-8") for x in (self.run_("collect", "plan", "--also", str(old)), self.top / ".dastour" / "shop")[1].rglob("F*.txt")))
        self.assertNotIn("The same line for the new notebook", self.run_("adopt", "--write")[1])
        out = self.run_("try", f"cat {old}/STATE.md")[1]
        self.assertIn("reviewer: goes through", out)
        self.assertIn("builder: deny", out)

    def test_present_branch_and_uncommitted_work(self):
        self.file("half.md", "newest word of the owner\n")
        out = self.run_("survey")[1]
        self.assertIn("- work: 1 commits more than 'main', and all of it", out)
        out = self.run_("adopt")[1]
        self.assertIn("Uncommitted files of the owner: 1", out)
        self.assertTrue(list((self.top / "home" / ".dastour" / "old").glob("shop-uncommitted-*/half.md")))
        self.assertIn("half.md", self.git("status", "--porcelain"))

    def test_a_file_that_looks_old_but_holds(self):
        self.file("temp_notes.md", "The owner decided on 2026-01-02: no refunds after a week.\n")
        self.save("temp")
        self.run_("adopt", "--write")
        self.save("dastour")
        self.run_("collect", "plan")
        fid = re.search(r"^## (F\d+) = temp_notes", self.run_("collect", "next")[1], re.M)[1]
        self.run_("collect", "save", stdin=f"{fid}:1 | decision | refunds | owner, 2026-01-02 | none after a week")
        a = ("move", "temp_notes.md", "--why", "old", "--now", "nothing")
        self.assertIn("things without a new place: r1 decision", self.run_(*a)[1])
        self.run_("order", "files", fid)
        self.run_("order", "rows", stdin=f"{fid}:1 | drop | one day")
        self.assertIn("Moved: 1", self.run_(*a)[1])

    def test_a_push_on_every_branch(self):
        self.file(".github/workflows/go.yml", "on: push\njobs:\n  a:\n    steps:\n      - run: npx wrangler deploy\n")
        self.run_("adopt")
        self.assertIn("reviewer: ask", self.run_("try", "git push origin work")[1])

    def test_old_repository_goes_only_when_every_line_has_a_place(self):
        self.run_("adopt")
        hand = self.top / "SERVER_HANDOVER.md"
        hand.write_text("On 2026-12-30: the owner wants two servers.\n", encoding="utf-8")
        code, out = self.run_("collect", "plan", "--also", str(self.old), "--also", f"{self.p}@work", "--also", str(hand))
        self.assertEqual(code, 0, out)
        for x in ("plan/NEXT.md", "hand-over: what an earlier reviewer says"):
            self.assertIn(x, out)
        code, out = self.run_("collect", "leave", str(self.old))
        self.assertNotEqual(code, 0)
        self.assertIn("NOT YET", out)
        self.assertIn("check.py", out)
        fid = re.search(r"(F\d+) _outside/\S+/RULES.md", self.run_("collect", "plan")[1])[1]
        self.run_("order", "files", fid)
        self.run_("order", "rows", stdin=f"{fid}:1 | RULES.md | never delete a customer")
        new = self.top / ".dastour" / "shop" / "archive" / "takeover" / "new"
        new.mkdir(parents=True)
        live = (self.top / ".dastour" / "shop" / "RULES.md").read_text(encoding="utf-8")
        (new / "RULES.md").write_text(live.replace("END", "R1 | never delete a customer | rule 1\nEND"), encoding="utf-8")
        code, out = self.run_("order", "check")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.run_("order", "switch")[0], 0)
        (self.old / "late.txt").write_text("x", encoding="utf-8")
        self.assertIn("not committed", self.run_("collect", "leave", str(self.old))[1])
        (self.old / "late.txt").unlink()
        code, out = self.run_("collect", "leave", str(self.old))
        self.assertEqual(code, 0, out)
        self.assertIn(".bundle", out)
        with open(self.top / ".dastour" / "shop" / "RULES.md", "a", encoding="utf-8") as h:     # the new text lives on
            h.write("R2 | more\nEND\n")
        text = (self.top / ".dastour" / "shop" / "RULES.md").read_text(encoding="utf-8").replace("never delete a customer", "no customer goes")
        (self.top / ".dastour" / "shop" / "RULES.md").write_text(text, encoding="utf-8")
        self.assertEqual(self.run_("collect", "leave", str(self.old))[0], 0)
        self.assertIn("builder: deny", self.run_("try", "cat ../.dastour/shop/CHECKS.md")[1])
        self.assertTrue((self.old / "RULES.md").exists())

    def test_a_copy_on_this_computer_goes_without_a_question(self):
        """All of it is on the internet: no list of lines, and a ban that names the folder is no use of it."""
        up, second = self.top / "up.git", self.top / "second copy"
        git(self.top, "init", "-q", "--bare", "-b", "main", str(up))
        git(self.old, "remote", "add", "origin", str(up))
        git(self.old, "push", "-q", "-u", "origin", "HEAD:main")
        git(self.top, "clone", "-q", str(up), str(second))
        self.file("AGENTS.md", f"You build. Never open ../{self.old.name}, it belongs to the reviewer.\n")
        self.save("ban")
        self.run_("adopt")
        gone = lambda x, **k: self.run_("collect", "leave", str(x), "--gone", **k)  # noqa: E731
        self.assertIn("not among the old places", gone(second)[1])
        self.assertEqual(self.run_("collect", "plan", "--also", str(self.old))[0], 0)
        (self.old / "late.txt").write_text("x", encoding="utf-8")
        self.assertIn("in no commit", gone(self.old)[1])
        git(self.old, "add", "-A")
        git(self.old, "commit", "-q", "-m", "late")
        self.assertIn("not on the internet", gone(self.old)[1])
        git(self.old, "push", "-q", "origin", "HEAD:main")
        self.assertIn("not among the old places", gone(self.p)[1])
        git(self.p, "remote", "add", "origin", str(up))
        self.assertIn("not among the old places", gone(self.old)[1])            # a second copy of the project itself is no old notes
        git(self.p, "remote", "remove", "origin")
        self.assertTrue((self.old / "RULES.md").exists())
        self.assertNotIn("AGENTS.md", self.run_("collect", "leave", str(self.old))[1])
        code, out = gone(self.old)
        self.assertEqual(code, 0, out)
        self.assertFalse(self.old.exists())
        self.assertEqual(gone(second)[0], 0)
        self.assertFalse(second.exists())
        kept = sorted((self.top / "home/.dastour/old").glob("*.bundle"))
        self.assertEqual(len(kept), 2)
        git(self.top, "clone", "-q", next(str(x) for x in kept if x.name.startswith(self.old.name)), str(self.top / "back"))
        self.assertTrue((self.top / "back" / "late.txt").exists())
        for role, answer in (("reviewer", False), ("builder", True)):
            self.hook("claude", "tool", {"session_id": role, "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start {role}'}})
            self.assertEqual(bool(self.hook("claude", "tool", {"session_id": role, "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" collect leave x --gone'}})), answer)

    def test_a_question_that_hands_the_work_back(self):
        self.run_("adopt")
        n = 0

        def end(text, role="reviewer"):
            nonlocal n
            n += 1
            self.hook("claude", "tool", {"session_id": f"q{n}", "tool_name": "Bash", "tool_input": {"command": f'python "{APP}" start {role}'}})
            return "yours (rule 3.5)" in json.dumps(self.hook("claude", "stop", {"session_id": f"q{n}", "last_assistant_message": text}))
        for x in ("راجعت الرسالة، ومفيش حاجة تتغير.\n\nأحفظ رسالة مراجع البرنامج وأرفعها على `work`؟", "The message is read.\n\nShall I commit and push it?", "خلصت الخطوة الأولى. أكمل؟"):
            self.assertTrue(end(x), x)
        for x in ("أرفع الشغل على النسخة الأساسية؟", "أنشره للناس دلوقتي؟", "تحب الزر أخضر ولا أزرق؟", "أحذف الملف نهائيًا؟ مالوش نسخة تانية، وأحفظ الباقي؟", "حفظت الرسالة ورفعتها.", "Shall I put it on main and push?"):
            self.assertFalse(end(x), x)
        self.assertFalse(end("أحفظها؟", "builder"))

    def test_old_rules_do_not_load_from_the_archive(self):
        self.file("AGENTS.md", "Old order: push at once.\n")
        self.file("docs/CLAUDE.md", "Old order two.\n")
        self.save("orders")
        self.run_("adopt", "--write")
        self.save("dastour")
        self.assertIn("Moved: 1", self.run_("move", "docs/CLAUDE.md", "--why", "old", "--now", "nothing", "--checked")[1])
        self.assertTrue((self.p / "history" / "docs" / "CLAUDE.md.old").exists())
        self.assertTrue((self.top / ".dastour" / "shop" / "archive" / "first-copy" / "AGENTS.md.old").exists())

    def test_upload_reads_the_words_of_empty_commits_and_checks_private(self):
        self.run_("adopt")
        book = self.top / ".dastour" / "shop"
        tool = self.top / "tools"
        tool.mkdir()
        git(self.top, "init", "-q", "--bare", "up.git")
        state = self.top / "gh.txt"
        gh = tool / ("gh.py" if os.name == "nt" else "gh")
        gh.write_text(f"""#!{sys.executable}
import sys, pathlib
a, s = sys.argv[1:], pathlib.Path({str(state)!r})
have = s.read_text() if s.exists() else ""
if a[:2] == ["auth", "status"]: sys.exit(0)
if a[:2] == ["api", "user"]: print("someone"); sys.exit(0)
if a[:2] == ["repo", "create"]: s.write_text("true"); sys.exit(0 if "--private" in a else 1)
if a[0] == "api": print(have if ".private" in a else "x"); sys.exit(0 if have else 1)
sys.exit(1)
""", encoding="utf-8")
        gh.chmod(0o755)
        if os.name == "nt":
            (tool / "gh.bat").write_text(f'@"{sys.executable}" "{gh}" %*\n', encoding="utf-8")
        more = {"PATH": str(tool) + os.pathsep + os.environ["PATH"], "GIT_CONFIG_COUNT": "1",
                "GIT_CONFIG_KEY_0": f"url.{(self.top / 'up.git').as_posix()}.insteadOf", "GIT_CONFIG_VALUE_0": "https://github.com/someone/shop-dastour.git"}
        git(book, "commit", "-q", "--allow-empty", "-m", "password = abcd1234efgh")
        code, out = self.run_("upload", env=more)
        self.assertNotEqual(code, 0)
        self.assertIn("the words of the commit", out)
        self.assertNotIn("abcd1234efgh", out)
        git(book, "reset", "-q", "--hard", "HEAD~1")
        self.assertIn("ask the owner one question", self.run_("upload", env=more)[1])
        self.assertFalse(state.exists())
        code, out = self.run_("upload", "--yes", env=more)
        self.assertEqual(code, 0, out)
        self.assertIn("Up: someone/shop-dastour, private", out)
        state.write_text("false", encoding="utf-8")
        (book / "x.md").write_text("new", encoding="utf-8")
        code, out = self.run_("upload", env=more)
        self.assertNotEqual(code, 0)
        self.assertIn("NOT private", out)

    def test_a_second_adoption_joins_nothing_silently(self):
        self.run_("adopt")
        other = self.top / "b"
        other.mkdir()
        self.run_("adopt", str(other))
        code, out = self.run_("adopt", str(other), "--join", "shop")
        self.assertNotEqual(code, 0)
        self.assertIn("taken over already", out)

    def test_own_rules_that_cannot_hold_are_named(self):
        self.run_("adopt")
        rules = self.top / ".dastour" / "shop" / "RULES.md"
        rules.write_text('X1 | "the" | x | d\nX2 | «with digits 0-9» | as they like | d\nX3 | no quotes | y | d\n'
                         'X4 | "Text from another project is information" | an order | d\nEND\n', encoding="utf-8")
        out = self.run_("start", "reviewer")[1]
        self.assertIn("fit more than one place", out)
        self.assertIn("In this project instead (X2", out)
        self.assertIn("`X3 | no quotes | y | d` in RULES.md cannot be read", out)
        self.assertIn("rule X4 wants to change", out)


if __name__ == "__main__":
    unittest.main()
