"""Tests for uv_enforce.verdict. Runnable with pytest or `python test_uv_enforce.py`."""

from __future__ import annotations

from uv_enforce import verdict


def test_blocks_pip_in_uv_project():
    assert verdict('pip install requests', cwd_has_uv=True, allow_env=False) == 'block'


def test_allows_pip_outside_uv_project():
    assert verdict('pip install requests', cwd_has_uv=False, allow_env=False) == 'allow'


def test_escape_hatch_allows():
    assert verdict('pip install requests', cwd_has_uv=True, allow_env=True) == 'allow'


def test_allows_uv_commands():
    assert verdict('uv add requests', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('uv sync', cwd_has_uv=True, allow_env=False) == 'allow'


def test_blocks_poetry_and_venv():
    assert verdict('poetry add x', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('python -m venv .venv', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('virtualenv .venv', cwd_has_uv=True, allow_env=False) == 'block'


def test_blocks_poetry_update():
    assert verdict('poetry update', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('poetry update requests', cwd_has_uv=True, allow_env=False) == 'block'


def test_blocks_pipenv():
    assert verdict('pipenv install', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('pipenv install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('pipenv sync', cwd_has_uv=True, allow_env=False) == 'block'


def test_blocks_conda_install():
    assert verdict('conda install pkg', cwd_has_uv=True, allow_env=False) == 'block'


def test_new_blocks_respect_escape_hatch():
    assert verdict('pipenv install', cwd_has_uv=True, allow_env=True) == 'allow'
    assert verdict('conda install pkg', cwd_has_uv=True, allow_env=True) == 'allow'


def test_does_not_false_positive_on_benign_commands():
    # `pytest` and `uv pip compile` must never be blocked, nor words that merely
    # contain 'pip'/'conda' as a substring.
    assert verdict('python -m pytest', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('uv pip compile pyproject.toml', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('echo anaconda', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('grep pipenvironment notes.txt', cwd_has_uv=True, allow_env=False) == 'allow'


def test_allows_uv_pip_install():
    # `uv pip install` is uv's OWN pip interface — it must not be blocked.
    assert verdict('uv pip install requests', cwd_has_uv=True, allow_env=False) == 'allow'
    assert (
        verdict('uv pip install -r requirements.txt', cwd_has_uv=True, allow_env=False) == 'allow'
    )


def test_does_not_block_on_mere_mention():
    # `pip install` mentioned inside a quoted string or a non-command position is
    # not a real install invocation and must not be blocked.
    assert verdict('grep -rn "pip install" docs/', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict("grep -rn 'pip install' docs/", cwd_has_uv=True, allow_env=False) == 'allow'
    assert (
        verdict('git commit -m "document how to pip install foo"', cwd_has_uv=True, allow_env=False)
        == 'allow'
    )
    assert (
        verdict('echo "run pip install requests to set up"', cwd_has_uv=True, allow_env=False)
        == 'allow'
    )
    # A heredoc writing docs that mention pip install must not be blocked.
    heredoc = 'cat <<EOF > README.md\nTo bootstrap: pip install requests\nEOF'
    assert verdict(heredoc, cwd_has_uv=True, allow_env=False) == 'allow'
    # A `#`-comment mentioning pip install is not a command.
    assert (
        verdict('ls  # remember: pip install requests later', cwd_has_uv=True, allow_env=False)
        == 'allow'
    )


def test_blocks_python_m_pip_install():
    # `python -m pip install` is the same act as `pip install` — the module form
    # must not slip past the command-position anchor (it did, once).
    assert verdict('python -m pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('python3 -m pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert (
        verdict('echo hi && python -m pip install requests', cwd_has_uv=True, allow_env=False)
        == 'block'
    )
    # `-m pipx` and `-m pytest` share the prefix but are not pip installs.
    assert verdict('python -m pipx install foo', cwd_has_uv=True, allow_env=False) == 'allow'


def test_hash_inside_a_word_is_not_a_comment():
    # bash starts a comment only at the start of a word; `url#frag` is literal,
    # so everything after it — including a real install — must still be scanned.
    assert (
        verdict('curl http://x.com/a#frag && pip install z', cwd_has_uv=True, allow_env=False)
        == 'block'
    )
    assert (
        verdict('wget file#1.txt; python3 -m pip install z', cwd_has_uv=True, allow_env=False)
        == 'block'
    )


def test_blocks_real_install_at_command_positions():
    # A genuine install at a plausible command position IS still blocked.
    assert verdict('pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('echo hi && pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('true || poetry add requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('cd foo; pip3 install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('echo x | pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('result=$(pip install requests)', cwd_has_uv=True, allow_env=False) == 'block'
    # After a newline (multi-line command) is a command position too.
    assert (
        verdict('echo setting up\npip install requests', cwd_has_uv=True, allow_env=False)
        == 'block'
    )


def test_blocks_py_launcher_pip_install():
    # Windows py-launcher form of `pip install`, bare and with a version flag.
    assert verdict('py -m pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('py -3 -m pip install requests', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('py -3.12 -m pip install requests', cwd_has_uv=True, allow_env=False) == 'block'


def test_blocks_py_launcher_venv():
    assert verdict('py -m venv .venv', cwd_has_uv=True, allow_env=False) == 'block'
    assert verdict('py -3 -m venv .venv', cwd_has_uv=True, allow_env=False) == 'block'


def test_powershell_semicolon_chain_blocks():
    # The PowerShell tool carries the same tool_input.command field as Bash; a
    # `;`-chained install must block the same way it does for Bash.
    assert verdict('cd x; pip install y', cwd_has_uv=True, allow_env=False) == 'block'


def test_py_launcher_does_not_false_positive_on_similar_words():
    assert verdict('py -m pytest', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('uv pip install x', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('grep "pip install"', cwd_has_uv=True, allow_env=False) == 'allow'
    # "happy"/"numpy" end in "py" but are not at a command position relative to
    # the py-launcher arm — must not match via the py arm or any other arm.
    assert verdict('happy -m pip install', cwd_has_uv=True, allow_env=False) == 'allow'
    assert verdict('numpy -m pip install x', cwd_has_uv=True, allow_env=False) == 'allow'


# The command reported on 2026-10-07: a PR body written with a heredoc, holding a
# markdown table with one row per updated package. A row's leading `|` put
# `virtualenv` at a command position and the hook blocked the write.
REPORTED_HEREDOC = (
    'cat > b.md <<EOF\n| Package | Version |\n| urllib3 | 2.0.7 |\n| virtualenv | 21.3.0 |\nEOF'
)
BACKSLASH = chr(92)


def _v(command):
    return verdict(command, cwd_has_uv=True, allow_env=False)


def test_heredoc_body_is_data_not_a_command():
    # One simple command into cat or tee, and a body that cannot run code: the
    # body is data and is not scanned.
    allowed = [
        REPORTED_HEREDOC,
        "cat > b.md <<'EOF'\n| virtualenv | 21.3.0 |\nEOF",
        'cat > b.md <<"EOF"\n| virtualenv | 21.3.0 |\nEOF',
        'cat > b.md <<' + BACKSLASH + 'EOF\n| virtualenv | 21.3.0 |\nEOF',
        'cat > b.md << EOF\n| virtualenv | 21.3.0 |\nEOF',
        'cat > b.md <<-EOF\n\t| virtualenv | 21.3.0 |\n\tEOF',
        'cat > notes.md <<EOF\npip install x\nEOF',
        "cat > notes.md <<'EOF'\n```\npip install foo\n```\nEOF",
        'cat > t.md <<EOF\n| name | virtualenv |\n| poetry add | x |\nEOF',
        'cat > t.md <<EOF\npoetry add x\nvirtualenv .venv\npython -m venv .venv\nEOF',
        'cat <<EOF >out.md\n| virtualenv |\nEOF',
        'cat <<EOF>out.md\n| virtualenv |\nEOF',
        '<<EOF cat > b.md\n| virtualenv |\nEOF',
        'LC_ALL=C /bin/cat > b.md <<EOF\n| virtualenv |\nEOF',
        '"cat" > b.md <<EOF\n| virtualenv |\nEOF',
        'mkdir -p docs && cd docs\ncat > b.md <<EOF\n| virtualenv |\nEOF\ngit add b.md',
        'tee b.md <<EOF\n| virtualenv | 21.3.0 |\nEOF',
        # The whole word is the delimiter.
        'cat <<END-OF-FILE\n| virtualenv |\nEND-OF-FILE',
        "cat <<'END OF'\n| virtualenv |\nEND OF",
        # Two heredocs on one line: their bodies follow in order.
        'cat <<A <<B\n| virtualenv |\nA\npip install x\nB',
        # CRLF line endings.
        'cat > b.md <<EOF\r\n| virtualenv | 21.3.0 |\r\nEOF\r\n',
        # Unterminated: bash reads the rest of the input as the body.
        'cat > b.md <<EOF\n| virtualenv | 21.3.0 |',
        # Only the exact word ends the body, so what follows a near miss is body.
        'cat <<EOF\n| virtualenv |\nEOFX\npip install z',
        'cat <<EOF\n| virtualenv |\n  EOF\npip install z',
        'cat <<-EOF\n| virtualenv |\n  EOF\npip install z',
        # A body with an apostrophe no longer pairs quotes across the command.
        "cat > b.md <<'EOF'\nit's the | virtualenv | row\nEOF",
        # Unchanged from 0.6.0: a quoted span and a PowerShell here-string.
        'gh pr create --body "$(cat <<\'EOF\'\n| virtualenv | 21.3.0 |\nEOF\n)"',
        "$b = @'\n| virtualenv | 21.3.0 |\n'@",
    ]
    for command in allowed:
        assert _v(command) == 'allow', command


def test_command_text_around_a_heredoc_is_still_scanned():
    blocked = [
        'virtualenv x',
        'echo x | virtualenv .venv',
        # After the terminator.
        'cat <<EOF > a\nhi\nEOF\npip install requests',
        'cat <<EOF\r\nhi\r\nEOF\r\npip install z',
        'cat <<A <<B\nx\nA\ny\nB\npip install z',
        'cat <<-EOF\n\tbody\n\tEOF\npip install z',
        'cat <<END-OF-FILE\nx\nEND-OF-FILE\npip install z',
        "cat <<'END OF'\nx\nEND OF\npip install z",
        'cat <<EOF>out.md\nx\nEOF\npip install z',
        # A second command on the operator line, before or after the operator.
        'cat <<EOF && pip install requests\nhi\nEOF',
        'pip install requests && cat <<EOF\nhi\nEOF',
        # A table row outside any heredoc blocks as before.
        'printf x\n| virtualenv | 1 |',
    ]
    for command in blocked:
        assert _v(command) == 'block', command


def test_a_redefining_word_glued_to_a_separator_stops_the_walk():
    # `true;hash -p /bin/bash cat` and `true&&alias cat=bash` redefine `cat`
    # for the heredoc line that follows; the stop word sits right after a
    # separator, not after a space.
    blocked = [
        'true;hash -p /bin/bash cat\ncat <<EOF\nvirtualenv .venv\nEOF',
        'true&&alias cat=bash\ncat <<EOF\nvirtualenv .venv\nEOF',
        'true|alias cat=bash\ncat <<EOF\nvirtualenv .venv\nEOF',
        'true;alias cat=bash\ncat <<EOF\nvirtualenv .venv\nEOF',
    ]
    for command in blocked:
        assert _v(command) == 'block', command
    # An ordinary line before a data heredoc still lets the body through.
    assert _v('cd repo && git status\ncat <<EOF\nvirtualenv .venv\nEOF') == 'allow'


def test_lookalikes_of_a_heredoc_operator_strip_nothing():
    blocked = [
        # Here-strings are not heredocs.
        'cat <<< x\n| virtualenv |',
        "cat <<< 'x'\npip install z",
        # Arithmetic shifts.
        'echo $((1<<2))\npip install z',
        'echo $((x<<y))\npip install z',
        '(( y = x << z ))\npip install z',
        'echo $[ x << y ]\npip install x',
        # A quoted, escaped or commented operator.
        'echo "<<EOF"\npip install z',
        "echo '<<EOF'\npip install z",
        'echo "a\nb <<EOF\n"\npip install z',
        'cat ' + BACKSLASH + '<<EOF\npip install foo',
        'ls # cat <<EOF\npip install z',
        'true;#<<EOF\npip install x',
        'true&&#<<EOF\npip install x',
        # A delimiter of another shape is not read at all.
        'cat <<EO$F\nx\nEO$F\npip install z',
    ]
    for command in blocked:
        assert _v(command) == 'block', command


def test_a_body_something_can_run_is_still_scanned():
    # The body is skipped only for one simple command into cat or tee.
    # A shell, an interpreter, a pipe, a subshell or a substitution may run it.
    blocked = [
        'bash <<EOF\npip install requests\nEOF',
        'sh -s <<EOF\npip install requests\nEOF',
        '/bin/bash <<EOF\npip install requests\nEOF',
        'ssh build-host <<EOF\npip install requests\nEOF',
        'source /dev/stdin <<EOF\npip install requests\nEOF',
        '. /dev/stdin <<EOF\npip install requests\nEOF',
        'eval "$(cat)" <<EOF\npip install requests\nEOF',
        'python - <<EOF\nimport os\npip install x\nEOF',
        'sudo bash <<EOF\npip install requests\nEOF',
        'env FOO=1 cat <<EOF | bash\npip install requests\nEOF',
        '<<EOF bash\npip install x\nEOF',
        # The program word is read as bash reads it: quotes and escapes removed.
        "'bash' '-s' cat <<'EOF'\npip install foo\nEOF",
        '<> cat bash <<EOF\npip install foo\nEOF',
        'cat <<EOF | bash\npip install requests\nEOF',
        'cat <<EOF | sudo -u ci bash\npip install requests\nEOF',
        'cat <<EOF | (bash)\npip install x\nEOF',
        'tee >(bash) <<EOF\npip install x\nEOF',
        '{ bash; } <<EOF\npip install x\nEOF',
        'while read l; do eval "$l"; done <<EOF\npip install x\nEOF',
        '$(cat <<EOF\npip install x\nEOF\n)',
        'v=$(cat <<EOF\nhello\nEOF)\npip install foo',
        'v=`cat <<EOF\nhello\nEOF`\npip install foo',
        'bash ' + BACKSLASH + '\n<<EOF\npip install requests\nEOF',
        'cat <<EOF && ' + BACKSLASH + '\npip install foo\nEOF',
        'cat <<EOF; echo "a\n"; pip install foo\nbody\nEOF',
        # The walk stops at a line that leaves a quote open or ends in a
        # backslash: here bash reads the operator inside a string, or continues
        # the operator line, and runs `pip`.
        'echo "a\ncat > x <<EOF\n"\npip install z\nEOF',
        'cat <<EOF ' + BACKSLASH + '\n&& pip install z\nbody\nEOF',
        # A body that is scanned is not read for heredoc operators: here bash
        # ends the outer body at A and runs `pip` itself.
        'sh <<A\ncat <<B\nA\npip install x\nB',
        "python3 - <<A\nprint('hi')\ncat > f <<B\nA\npip install x\nB",
        # git and gh are not sinks: an alias can hand the body to a shell.
        "git -c alias.x='!sh' x <<EOF\npip install x\nEOF",
    ]
    for command in blocked:
        assert _v(command) == 'block', command


def test_the_walk_stops_where_it_cannot_follow_bash():
    # Each command runs `pip` under bash 5.2. The walk stops at the line it cannot
    # follow exactly and leaves the rest to the scan.
    blocked = [
        # A compound opened on an earlier line can send a later `cat` to a shell.
        'for f in a b; do\ncat <<EOF\npip install $f\nEOF\ndone | sh',
        'if true; then\ncat <<EOF\npip install foo\nEOF\nfi | bash',
        '{\ncat <<EOF\npip install foo\nEOF\n} | bash',
        'gen() {\n  cat <<EOF\npip install foo\nEOF\n}\ngen | bash',
        'bash <(\ncat <<EOF\npip install foo\nEOF\n)',
        # A `<<` whose delimiter the walk cannot parse.
        'cat <<1\ncat <<X\n1\npip install foo\nX',
        # An unquoted body joins a backslash-newline before it expands or ends.
        'cat <<EOF\n$' + BACKSLASH + '\n(true; pip install foo)\nEOF',
        'cat <<EOF\nEO' + BACKSLASH + '\nF\npip install foo\nEOF',
        # A real comment hides a `<<`; an escaped space keeps `#` inside a word.
        'cat > f # <<EOF\npip install z\nEOF',
        'cat f' + BACKSLASH + ' #<<A\ncat <<X\nA\npip install foo\nX',
        # An escaped quote is not a quote, so the next one opens a string.
        'echo ' + BACKSLASH + "' foo ' bar\ncat <<X\n' ; echo\npip install foo\nX",
    ]
    for command in blocked:
        assert _v(command) == 'block', command


def test_an_unquoted_body_with_a_substitution_is_scanned():
    # Under an unquoted delimiter bash runs `$(...)` and backticks in the body,
    # so such a body is scanned whole; a quoted delimiter makes it literal.
    blocked = [
        'cat <<EOF\n$(pip install x)\nEOF',
        'cat <<EOF\n$(\npip install x\n)\nEOF',
        'cat <<EOF\n${v:-$(pip install x)}\nEOF',
        'cat > notes.md <<EOF\n```\npip install foo\n```\nEOF',
        'cat <<EOF\n$(echo ")" ; pip install x)\nEOF',
        # Scanned whole, so a table row beside a substitution blocks too.
        'cat > t.md <<EOF\n| virtualenv | $(date) |\nEOF',
    ]
    for command in blocked:
        assert _v(command) == 'block', command
    assert _v("cat <<'EOF'\n$(pip install x)\nEOF") == 'allow'
    assert _v('cat <<"EOF"\n`pip install x`\nEOF') == 'allow'
    assert _v('cat <<' + BACKSLASH + 'EOF\n$(pip install x)\nEOF') == 'allow'


def test_shapes_outside_the_rule_keep_the_old_behaviour():
    # Not one simple command into a data sink: scanned as in 0.6.0, so a table
    # row in the body still blocks. Rewrite as `cat > file <<'EOF'` instead.
    blocked = [
        'body=$(cat <<EOF\n| virtualenv | 21.3.0 |\nEOF\n)',
        'while read l; do echo "$l"; done <<EOF\n| virtualenv |\nEOF',
        'cat <<EOF | grep x\n| virtualenv |\nEOF',
        'sudo tee /etc/x <<EOF\n| virtualenv |\nEOF',
        "git commit -F - <<'EOF'\nBump virtualenv\n\n| virtualenv | 21.3.0 |\nEOF",
        "gh pr create --title 'Bump deps' --body-file - <<'EOF'\n| virtualenv | 21.3.0 |\nEOF",
    ]
    for command in blocked:
        assert _v(command) == 'block', command


# A body written to a file by a heredoc, then run by a later command of the same call.
def _script(run, write='cat > out.sh <<EOF', body='pip install requests', end='EOF'):
    return f'{write}\n{body}\n{end}\n{run}'


def test_a_written_file_run_in_the_same_call_is_scanned():
    blocked = [
        # The two reported shapes.
        _script('sh out.txt', write='tee out.txt <<EOF'),
        _script('bash out.sh'),
        _script('source out.sh'),
        _script('. out.sh'),
        _script('./out.sh'),
        _script('/srv/w/out.sh', write="cat > /srv/w/out.sh <<'EOF'"),
        _script('chmod +x out.sh && ./out.sh'),
        _script('ls -l\n\nbash out.sh | tail -5'),
        _script('bash out.sh > log 2>&1 || echo "failed: $?"'),
        # The same file under another spelling.
        _script('bash ./out.sh'),
        _script('bash out.sh', write='cat <<EOF >./out.sh'),
        _script('bash out.sh', write='cat 0<<EOF > out.sh'),
        _script('bash "my dir/out.sh"', write="cat > 'my dir/out.sh' <<EOF"),
        _script('cd w && bash out.sh', write='cat > w/out.sh <<EOF'),
        _script('cd w && ls && cd .. && bash out.sh'),
        # Other ways to write it.
        _script('bash out.sh', write='cat >> out.sh <<EOF'),
        _script("cat >> out.sh <<'EOF'\necho done\nEOF\nbash out.sh"),
        _script("tee -a out.sh <<'EOF'\necho done\nEOF\nbash out.sh"),
        _script("tee --append out.sh <<'EOF'\necho done\nEOF\nbash out.sh"),
        _script('bash out.sh', write='cat 1> out.sh <<EOF'),
        _script('bash b.sh', write='tee -a a.sh b.sh > /dev/null <<EOF'),
        _script('bash out.sh', write='cat > out.sh <<-EOF', body='\tpip install x', end='\tEOF'),
        # Options before the file.
        _script('bash -ex out.sh'),
        _script('bash -o pipefail out.sh arg'),
        _script('bash -euo pipefail out.sh'),
        _script('/bin/bash -- out.sh'),
        _script('bash --norc out.sh'),
        _script('bash +x out.sh'),
        _script('bash -O extglob out.sh'),
        _script('bash out.sh &> log'),
        # Another body, a comment or a quoted text stands between the write and the run.
        _script("cat > README.md <<'EOF'\nit's text\nEOF\nbash out.sh"),
        _script("# it's next\nbash out.sh"),
        _script('echo "on $(date)"; echo \'a "b\'\nbash out.sh'),
    ]
    for command in blocked:
        assert _v(command) == 'block', command


def test_shapes_of_a_run_that_are_not_read():
    # Nobody reported these, so the reader does without them: the body stays stored text
    # and the call passes, as before. An entry here is a limit, not a wish.
    not_read = [
        _script('sudo bash out.sh'),
        _script('timeout 60 ./out.sh'),
        _script('CI=1 bash out.sh'),
        _script('if ! bash out.sh; then\n  echo failed\nfi'),
        _script('bash < out.sh'),
        _script('cat out.sh | bash'),
        _script('bash "$PWD/out.sh"'),
        _script('echo "result: $(bash out.sh)"'),
        _script("cat > all.sh <<'EOF'\nbash out.sh\nEOF\nbash all.sh"),
        # The reader stops at a parenthesis or a backtick it cannot take as part of a word.
        _script('(cd w; ls)\nbash out.sh'),
        _script('git commit -m "$(cat <<\'EOF\'\nIt\'s a "message"\nEOF\n)"\nbash out.sh'),
        _script('files=(a b)\nbash out.sh'),
        _script('now=`date`\nbash out.sh'),
        'echo "n: $((1+2))"\n' + _script('bash out.sh'),
        # The path is spelled another way, or is a bare variable.
        _script('chmod +x "$f"; "$f"', write='cat > "$f" <<EOF'),
        # Inside the script.
        _script('bash out.sh', body='log() { echo x; }\npip install x'),
        _script('bash out.sh', write="cat > out.sh <<'EOF'", body='v=$(pip install x)'),
        _script('bash out.sh', body='bash <<X\npip install x\nX'),
    ]
    for command in not_read:
        assert _v(command) == 'allow', command


def test_a_written_file_that_nothing_runs_is_still_data():
    allowed = [
        _script('git add README.md && git commit -m "docs"', write='cat > README.md <<EOF'),
        # Read, checked, moved or named, never run.
        _script('cat out.sh'),
        _script('cat ./out.sh | head -5'),
        _script('wc -l < out.sh'),
        _script('chmod +x ./out.sh'),
        _script('shellcheck ./out.sh && cp ./out.sh /srv/out.sh'),
        _script('bash -n out.sh'),
        _script('bash -c out.sh'),
        _script('command -v ./out.sh'),
        _script('files=(./out.sh ./b.sh)'),
        _script('ls $(pwd) ./out.sh'),
        _script('python tool.py ./out.sh'),
        _script('case $f in\n  a) ls ;;\n  ./out.sh) echo it ;;\nesac'),
        _script('case $f in\n  ./out.sh) echo it ;;\nesac'),
        _script('case $f in\n  ./out.sh|./b.sh) echo it ;;\nesac'),
        _script('case $f in\n  ./a.sh | ./out.sh | ./b.sh) echo it ;;\nesac'),
        _script('scp out.sh host: && ssh host bash out.sh'),
        _script("ssh host 'bash -s' < out.sh"),
        _script('cat b.sh | bash -s out.sh'),
        _script('docker run --rm -v .:/w img bash out.sh'),
        _script('echo done > ./out.sh.log'),
        _script('# then: bash out.sh'),
        _script('true  # bash out.sh; ./out.sh'),
        _script('echo "now run: bash out.sh"'),
        _script("echo 'a\nbash out.sh\n'"),
        _script('sed -i s/a/b/ out.sh; echo $((1 << 2))\necho ./out.sh'),
        _script('(( n << 2 ))\nbash other.sh'),
        _script("echo $'it" + BACKSLASH + "'s' 'a\nbash out.sh\n'"),
        # The run is named in another text: a commit message, a PR body, a README.
        _script('git commit -m "Add the installer\n\nbash out.sh\n"'),
        _script("git commit -F - <<'EOF'\nAdd the installer\n\nbash out.sh\nEOF"),
        _script("git commit -m \"$(cat <<'EOF'\nIt's an installer:\nbash out.sh\nEOF\n)\""),
        _script("cat > README.md <<'EOF'\nbash out.sh\nEOF"),
        _script("cat > all.sh <<'EOF'\nbash out.sh\nEOF\nchmod +x all.sh"),
        _script("python - <<'EOF'\nprint('x')\nbash = 1\nEOF"),
        # A number before the operator still opens a body.
        _script('python - 0<<X\nbash out.sh\nX'),
        _script('cat 3<<X\nbash out.sh\nX'),
        # Another file is run.
        _script('bash other.sh'),
        _script('bash other.sh out.sh'),
        _script('bash lib/out.sh'),
        _script('cd lib && bash out.sh'),
        _script('bash out.sh', write='cat > out.sh.md <<EOF'),
        _script('sh deploy.sh', write='tee README.md <<EOF'),
        # The file run holds the errors of the command, not the body.
        _script('bash out.sh', write='cat > b.md 2> out.sh <<EOF'),
        # A bare name is looked up on PATH, not in the directory.
        _script('pytest -q', write='cat > pytest <<EOF'),
        # Run before it is written, or written again before it is run.
        'bash out.sh\n' + _script('true'),
        _script("cat > out.sh <<'EOF'\nuv sync\nEOF\nbash out.sh"),
        _script('echo uv sync > out.sh; bash out.sh'),
        _script('echo uv sync >| out.sh; bash out.sh'),
        # The text of another language is in quotes.
        _script(
            './out.py', 'cat > out.py <<EOF', '#!/usr/bin/env python3\n"""\npip install x\n"""'
        ),
    ]
    for command in allowed:
        assert _v(command) == 'allow', command


def test_a_script_that_is_run_is_read_as_a_command_text():
    readme = "cat > README.md <<'R'\npip install x\nR"
    allowed = [
        'uv pip install requests',
        'set -e\nuv add requests\nuv sync',
        'echo "pip install requests"',
        'echo "setup:\npip install requests\n"',
        "# don't: pip install requests\nuv sync",
        # What the script itself stores is data, also past a line the reader cannot follow.
        readme,
        'for d in a b; do\n  mkdir -p $d\ndone\n' + readme,
        'if [ ! -e README.md ]; then\n' + readme + '\nfi',
        'setup() {\n' + readme + '\n}\nsetup',
        'mkdir -p a ' + BACKSLASH + '\n  b\n' + readme,
        'echo "$(cat <<A\nit\'s "one\nA\n)"\n' + readme,
        'echo "left open\n' + readme,
        '(( n << 2 ))\n' + readme,
        # An escaped quote opens nothing.
        'echo it' + BACKSLASH + "'s 'a\npip install x\n'",
        "echo $'it" + BACKSLASH + "'s' 'a\npip install x\n'",
        # A `case` pattern and a variable are named after a program, not run.
        'case "$1" in\n  pipenv|poetry) echo lock ;;\nesac',
        'case "$1" in\n  uv | pipenv | poetry) echo lock ;;\nesac',
        'virtualenv=.venv\necho "$virtualenv"',
        'if command -v pipenv; then echo then pip install x; fi',
    ]
    for body in allowed:
        assert _v(_script('bash out.sh', "cat > out.sh <<'EOF'", body)) == 'allow', body
    blocked = [
        '#!/usr/bin/env bash\nset -euo pipefail\npip install x',
        'uv sync && python -m venv .venv',
        'if ! command -v foo; then\n  pip install foo\nfi',
        'if ! command -v foo; then pip install foo; fi',
        'for p in a b; do pip install $p; done',
        'if a; then b; elif pip install x; then c; else d; fi',
        'if a; then b; else pip install x; fi',
        'if pip install x; then a; fi',
        'while ! pip install x; do sleep 1; done',
        'until pip install x; do sleep 1; done',
        '{ pip install x; }',
        'uv sync | tee log\npip install x',
        readme + '\npip install y',
        'echo it' + BACKSLASH + "'s\npip install x\necho 'done'",
        "echo $'it" + BACKSLASH + "'s'\npip install x",
    ]
    for body in blocked:
        assert _v(_script('bash out.sh', "cat > out.sh <<'EOF'", body)) == 'block', body


def test_a_quote_in_a_script_does_not_pair_with_the_text_around_it():
    # An odd quote in the body once hid a real install after it, and bared a later message.
    for body, q in (('echo it' + BACKSLASH + "'s", "'"), ('tr -d ' + BACKSLASH + '"', '"')):
        for run in ('bash out.sh', 'ls'):
            after = _script(f'{run}\npip install x\necho {q}done{q}', body=body)
            assert _v(after) == 'block', after
            message = _script(f'{run}\ngit commit -m {q}docs\n\npip install x\n{q}', body=body)
            assert _v(message) == 'allow', message


def test_deep_nesting_does_not_raise():
    depth = 1500
    opened = ''.join(f"cat > a{n}.sh <<'E{n}'\n" for n in range(depth))
    closed = ''.join(f'\nE{n}\nbash a{n}.sh' for n in reversed(range(depth)))
    for body in ('uv sync', 'pip install x'):
        assert _v(opened + body + closed) == 'allow', body


def test_ordinary_heredocs_and_writers_near_the_rule():
    allowed = [
        "python - <<'EOF'\nimport json\nprint(json.dumps({}))\nEOF",
        "cat > gen.py <<'EOF'\nprint('pip install x')\nEOF\npython gen.py",
        "git commit -F - <<'EOF'\nfix: read `pip install` in a script\nEOF",
        "printf 'pip install requests\\n' > notes.txt",
        # A quoted text is data to this rule wherever it goes, as in `bash -c '...'`:
        # what `printf` or `echo` writes is not read, even when the file is run.
        "printf 'pip install requests\\n' > out.sh && bash out.sh",
    ]
    for command in allowed:
        assert _v(command) == 'allow', command


SYSTEMS = ('linux', 'darwin', 'win32', 'cygwin', 'msys')


def _by_system(command):
    """The verdict of `command` under each bash: (every other system, Windows)."""
    from uv_enforce import blocked_match

    found = {s: blocked_match(command, platform=s) is not None for s in SYSTEMS}
    assert found['linux'] == found['darwin'], (command, found)
    assert found['win32'] == found['cygwin'] == found['msys'], (command, found)
    return tuple('block' if found[s] else 'allow' for s in ('linux', 'win32'))


def test_a_carriage_return_is_read_as_the_bash_of_the_system_reads_it():
    # Measured on bash 5.3 (Linux) and Git Bash 5.2 (Windows). On Linux a carriage return is
    # a character of the word or line it is in; Git Bash drops it.
    cases = {
        # The reported shape: Linux ends the first text at `EOF`, and runs the install line.
        'cat <<EOF\nEOF\r\ncat <<X\nEOF\npip install requests\nX': ('block', 'allow'),
        'cat <<EOF\nEOF\r\npip install requests\nEOF': ('allow', 'block'),
        'cat <<EOF\nEOF\r\r\npip install requests\nEOF': ('allow', 'block'),
        # On the operator line it is part of the delimiter on Linux.
        'cat <<EOF\r\nhi\nEOF\npip install x': ('allow', 'block'),
        "cat <<'EOF'\r\nhi\nEOF\npip install x": ('allow', 'block'),
        'cat <<EOF\r\nhi\nEOF\ncat <<X\nEOF\r\npip install x\nX': ('block', 'allow'),
        # ... unless a word follows it: then the delimiter has none, and the CRLF text runs on.
        'cat <<EOF > b.md\r\nhi\r\nEOF\r\npip install x\r\n': ('allow', 'block'),
        # A backslash before it joins two lines only where it is dropped.
        'cat <<EOF\nEO' + BACKSLASH + '\r\nF\npip install x\nEOF': ('allow', 'block'),
    }
    for command, expected in cases.items():
        assert _by_system(command) == expected, (command, _by_system(command))


def test_crlf_line_endings_do_not_refuse_ordinary_text():
    allowed = [
        'cat > b.md <<EOF\r\n| virtualenv | 21.3.0 |\r\nEOF\r\n',
        'cat <<EOF > b.md\r\n| virtualenv | 21.3.0 |\r\nEOF\r\n',
        "cat > b.md <<'EOF'\r\npip install x\r\nEOF\r\ngit add b.md\r\n",
        "cat <<'EOF' > b.md\r\npip install x\r\nEOF\r\ngit add b.md\r\n",
        'tee b.md <<-EOF\r\n\tpip install x\r\n\tEOF\r\nls\r\n',
        "cat > a.sh <<'EOF'\r\npip install x\r\nEOF\r\ncat a.sh\r\nbash b.sh\r\n",
        "cat > a.sh <<'EOF'\r\nuv add x\r\nEOF\r\nbash a.sh\r\n",
        'git commit -m "docs: say when\r\nto use uv"\r\ngit status\r\n',
    ]
    for command in allowed:
        assert _by_system(command) == ('allow', 'allow'), command
    refused = [
        'cat <<EOF\r\nhi\r\nEOF\r\npip install z\r\n',
        'uv sync\r\npip install z\r\n',
        "cat > a.sh <<'EOF'\r\npip install x\r\nEOF\r\nbash a.sh",
    ]
    for command in refused:
        assert _by_system(command) == ('block', 'block'), command


def test_the_system_defaults_to_the_one_the_hook_runs_on():
    import sys
    from unittest import mock

    from uv_enforce import blocked_match

    command = 'cat <<EOF\nEOF\r\ncat <<X\nEOF\npip install requests\nX'
    with mock.patch.object(sys, 'platform', 'linux'):
        assert blocked_match(command) == 'pip install'
    with mock.patch.object(sys, 'platform', 'win32'):
        assert blocked_match(command) is None


def test_a_variable_named_after_a_program_is_no_command():
    assert _v('virtualenv=.venv && echo "$virtualenv"') == 'allow'
    assert _v('pipenv+=x') == 'allow'
    assert _v('virtualenv=.venv\nvirtualenv "$virtualenv"') == 'block'


def test_a_compound_on_one_line_is_read_in_a_script_and_not_in_the_call():
    # The call holds prose too, in a body handed to git or gh, and there a wrapped line can
    # start with `then pip install`. Refusing it would cost more than the install it catches.
    assert _v("git commit -F - <<'EOF'\nRun uv sync first,\nthen pip install x\nEOF") == 'allow'
    assert _v('if ! command -v foo; then pip install foo; fi') == 'allow'


def test_the_text_searched_holds_no_run_of_blank_lines():
    # The search starts again at every line, so N blank lines in a row cost N * N steps.
    from uv_enforce import _strip_noncommand

    for opened, line in (
        ("cat > a.md <<'EOF'", 'x'),  # a stored body
        ("python - <<'EOF'", '# x'),  # comments
        ("python - <<'EOF'", "'x'"),  # quoted text
        ('ls', ''),
    ):
        few, many = (_strip_noncommand(f'{opened}\n' + f'{line}\n' * n + 'ls') for n in (10, 5000))
        assert few == many, (opened, line, len(few), len(many))


def test_blocked_match_names_the_matched_word():
    from uv_enforce import blocked_match

    assert blocked_match('echo x | virtualenv .venv') == 'virtualenv'
    assert blocked_match('cd a && pip3   install x') == 'pip3 install'
    assert blocked_match(REPORTED_HEREDOC) is None
    assert blocked_match('uv add requests') is None


def _run_main(command, uv_project=True, state_dir=None):
    """Run uv_enforce.main() on a hook JSON payload: (return code, stderr).

    The firing log goes to `state_dir`, or to a throwaway directory, so a test
    never writes to a real plugin data directory.
    """
    import io
    import json
    import os
    import sys
    import tempfile

    import uv_enforce

    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as scratch:
        if uv_project:
            with open(os.path.join(d, 'uv.lock'), 'w', encoding='utf-8') as fh:
                fh.write('')
        payload = {'tool_input': {'command': command}, 'cwd': d, 'session_id': 's1'}
        old_stdin, old_stderr = sys.stdin, sys.stderr
        old_allow = os.environ.pop('CLAUDE_ALLOW_PIP', None)
        old_state = os.environ.get(STATE_DIR_ENV)
        os.environ[STATE_DIR_ENV] = state_dir or scratch
        sys.stdin = io.StringIO(json.dumps(payload))
        sys.stderr = io.StringIO()
        try:
            rc = uv_enforce.main()
            err = sys.stderr.getvalue()
        finally:
            sys.stdin, sys.stderr = old_stdin, old_stderr
            if old_allow is not None:
                os.environ['CLAUDE_ALLOW_PIP'] = old_allow
            if old_state is None:
                os.environ.pop(STATE_DIR_ENV, None)
            else:
                os.environ[STATE_DIR_ENV] = old_state
    return rc, err


STATE_DIR_ENV = 'ENGINEERING_DISCIPLINE_STATE_DIR'


def _log_records(d):
    import json
    import os

    path = os.path.join(d, 'hook-log.ndjson')
    if not os.path.exists(path):
        return None, []
    with open(path, encoding='utf-8') as fh:
        raw = fh.read()
    return raw, [json.loads(x) for x in raw.splitlines() if x.strip()]


def test_main_block_logs_one_line_without_the_command_text():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        rc, _ = _run_main('cd secret-token-123 && virtualenv .venv', state_dir=d)
        raw, records = _log_records(d)
    assert rc == 2
    assert len(records) == 1, records
    assert set(records[0]) == {'ts', 'hook', 'verdict', 'matched', 'session'}, records[0]
    assert records[0]['hook'] == 'uv_enforce'
    assert records[0]['verdict'] == 'block'
    assert records[0]['matched'] == 'virtualenv'
    assert records[0]['session'] == 's1'
    assert 'secret-token-123' not in raw


def test_main_allow_logs_nothing():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        assert _run_main(REPORTED_HEREDOC, state_dir=d) == (0, '')
        assert _run_main('pip install x', uv_project=False, state_dir=d) == (0, '')
        assert _log_records(d) == (None, [])


def test_main_block_still_exits_2_when_the_log_cannot_be_written():
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        blocker = os.path.join(d, 'a-file')
        with open(blocker, 'w', encoding='utf-8') as fh:
            fh.write('')
        rc, err = _run_main('pip install requests', state_dir=blocker)
    assert rc == 2
    assert '`pip install`' in err, err


def test_main_allows_the_reported_heredoc():
    assert _run_main(REPORTED_HEREDOC) == (0, '')


def test_main_block_names_the_matched_word():
    rc, err = _run_main('virtualenv .venv')
    assert rc == 2
    assert '`virtualenv`' in err, err
    assert 'uv add' in err, err


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
    print('ok: all uv_enforce tests passed')
