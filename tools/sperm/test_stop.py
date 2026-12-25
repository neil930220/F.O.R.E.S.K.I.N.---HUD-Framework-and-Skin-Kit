"""S.P.E.R.M. stopped by Ctrl+C, without a game: python3 tools/sperm/test_stop.py
The key is pressed at the moments that matter: while Python holds the locks of all jobs (concurrent.futures.wait), while a
result is taken, while the cache is saved, and a second time while the last pictures are finished. Each time the work has to
end by itself, say that it was stopped, and have saved everything it took."""
import os, sys, time, signal, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
JOBS, LIMIT = 60, 20                                    # (0.1 s each in 4 processes; seconds until it counts as hanging)
CASES = {'enter': 'the locks are being taken', 'exit': 'the locks are being given back', 'take': 'a result is taken',
         'save': 'the cache is saved', 'twice': 'again while the last ones are finished'}


def slow(job):
    time.sleep(.1)
    return job


def play(app, case):
    """one case in a process of its own: prints what run_pool() gave back"""
    sys.path.insert(0, app)
    import concurrent.futures._base as base
    import sperm
    calls, got, saved = {}, [], []

    def press(where, at):
        calls[where] = calls.get(where, 0) + 1
        if where == case and calls[where] == at: signal.raise_signal(signal.SIGINT)

    class Locks(base._AcquireFutures):
        def __enter__(s):
            for i, f in enumerate(s.futures):
                f._condition.acquire()
                if i == len(s.futures) // 2: press('enter', 3)

        def __exit__(s, *a):
            for i, f in enumerate(s.futures):
                if i == len(s.futures) // 2: press('exit', 3)
                f._condition.release()
    base._AcquireFutures = Locks

    def take(r):
        if case == 'twice' and len(got) == 5: signal.raise_signal(signal.SIGINT)
        press('take', 5)
        got.append(r)

    def save():
        press('save', 1)
        if case == 'twice' and not saved: signal.raise_signal(signal.SIGINT)
        saved.append(len(got))
    empty = tempfile.mkdtemp(prefix='sperm_none_')
    open(os.path.join(empty, 'plugins.txt'), 'w').close()
    spec = dict(mode='data', data=empty, plugins=os.path.join(empty, 'plugins.txt'), ini=os.path.join(empty, 'none.ini'))
    # (save() comes every ten seconds and at the end: in this short work only at the end)
    r = sperm.run_pool(slow, list(range(JOBS)), 4, spec, 'done', 60, take, save)
    os.remove(os.path.join(empty, 'plugins.txt')); os.rmdir(empty)
    print('\nRESULT stopped=%s got=%d saved=%s' % (r, len(got), saved[-1] if saved else None))


def app():
    """app\\ as the package has it, in a temporary folder"""
    r = subprocess.run([sys.executable, os.path.join(HERE, 'build.py'), '--app'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.split('app written to ', 1)[1].split(' [')[0]


def main():
    import shutil
    folder, bad = app(), 0
    for case, what in CASES.items():
        t = time.time()
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), case, folder], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
        try:
            out = p.communicate(timeout=LIMIT)[0]
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            out = p.communicate()[0] + '\nit hangs'
        end = [l for l in out.splitlines() if l.startswith('RESULT')]
        v = dict(x.split('=') for x in end[0].split()[1:]) if end else {}
        # (stopped at the end: what is still in the four processes is finished and saved)
        ok = p.returncode == 0 and v.get('stopped') == 'True' and v['got'] == v['saved'] and (case == 'save' or int(v['got']) < JOBS)
        bad += not ok
        print('%s  Ctrl+C while %s: %s (%.1f s)' % ('ok ' if ok else 'BAD', what, end[0][7:] if end else out.strip().splitlines()[-1][:100], time.time() - t))
    shutil.rmtree(os.path.dirname(os.path.dirname(folder)))
    return bad


if __name__ == '__main__':
    if len(sys.argv) == 3: play(sys.argv[2], sys.argv[1])
    else: sys.exit(1 if main() else 0)
