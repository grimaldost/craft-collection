"""ruff_format formats when the session names an environment file that is not beside the hook.

Contract under test. `UV_ENV_FILE`, when relative, names a file of the user's own folder, and uv
stops when it does not find it. The hook starts uvx in the folder of the plugin, where there is
none, so it leaves the variable out: the formatter needs no environment file. The control shows
that the same variable stops a plain uvx started there.

Runnable with pytest or `python test_ruff_format_env_file.py`. It needs `uvx` and ruff, which
uvx downloads when its cache has none.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'ruff_format.py'
TIMEOUT = 120


def test_an_environment_file_that_is_not_there_does_not_stop_the_format():
    with tempfile.TemporaryDirectory() as name:
        project = Path(name).resolve() / 'project'
        project.mkdir()
        (project / '.env').write_text('TABLES=1\n', encoding='utf-8')
        (project / 'ruff.toml').write_text('[format]\nquote-style = "single"\n', encoding='utf-8')
        file = project / 'a.py'
        file.write_text('x = "a"\n', encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if k.upper() != 'UV_NO_ENV_FILE'}
        env.update(UV_ENV_FILE='.env', ENGINEERING_DISCIPLINE_STATE_DIR=name)

        control = subprocess.run(
            ['uvx', 'ruff', '--version'],  # noqa: S607 - the PATH's uvx, as the hook starts it
            cwd=SCRIPT.parent,
            env=env,
            capture_output=True,
            timeout=TIMEOUT,
        )
        assert control.returncode != 0 and b'.env' in control.stderr, control

        edit = {'tool_name': 'Edit', 'tool_input': {'file_path': str(file)}}
        done = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(SCRIPT)],
            input=json.dumps({'cwd': str(project), 'tool_calls': [edit]}).encode('utf-8'),
            cwd=SCRIPT.parent,
            env=env,
            capture_output=True,
            timeout=TIMEOUT,
        )
        assert (done.returncode, done.stdout, done.stderr) == (0, b'', b''), done
        assert file.read_text(encoding='utf-8') == "x = 'a'\n", file.read_bytes()


if __name__ == '__main__':
    test_an_environment_file_that_is_not_there_does_not_stop_the_format()
    print('ok: an environment file that is not there does not stop the format')
