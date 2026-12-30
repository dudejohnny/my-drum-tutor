from dataclasses import make_dataclass
from queue import Empty, SimpleQueue
from threading import Thread

Job = make_dataclass("Job", ["kind", "id", "run"], frozen=True, slots=True)
Result = make_dataclass("Result", ["kind", "id", "value"], frozen=True, slots=True)
Worker = make_dataclass("Worker", ["submit", "results", "close"], frozen=True, slots=True)


def drained(queue):
    while True:
        try:
            yield queue.get_nowait()
        except Empty:
            return


def open_worker():
    jobs = SimpleQueue()
    done = SimpleQueue()
    pending = {}
    closing = False

    def take(job):
        nonlocal closing
        if job is None:
            closing = True
        else:
            pending[job.kind] = job

    def collect():
        for job in drained(jobs):
            take(job)

    def run():
        while True:
            if not pending and not closing:
                take(jobs.get())
            collect()
            if closing:
                return
            job = pending.pop(next(iter(pending)))

            def should_stop(kind=job.kind):
                collect()
                return closing or kind in pending

            value = job.run(should_stop)
            if not should_stop():
                done.put(Result(job.kind, job.id, value))

    thread = Thread(target=run, name="worker", daemon=True)
    thread.start()

    def close():
        jobs.put(None)
        thread.join()

    return Worker(jobs.put, lambda: list(drained(done)), close)
