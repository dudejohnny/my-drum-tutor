from dataclasses import make_dataclass, replace

TrainerSetup = make_dataclass(
    "TrainerSetup",
    ["song_bpm", "start_bpm", "end_bpm", "step", "step_unit", "success_score", "needed"],
    frozen=True,
    slots=True,
    kw_only=True,
)
Trainer = make_dataclass(
    "Trainer",
    ["setup", "tempos", "step_index", "successes", "done", ("last_score", float, None)],
    frozen=True,
    slots=True,
)


def step_bpm(trainer_setup):
    if trainer_setup.step_unit == "percent":
        return max(1, round(trainer_setup.song_bpm * trainer_setup.step / 100))
    return max(1, trainer_setup.step)


def tempos(trainer_setup):
    step = step_bpm(trainer_setup)
    climb = []
    bpm = trainer_setup.start_bpm
    while bpm < trainer_setup.end_bpm:
        climb.append(bpm)
        bpm += step
    return [*climb, trainer_setup.end_bpm]


def begin(trainer_setup):
    return Trainer(trainer_setup, tempos(trainer_setup), 0, 0, False)


def after_pass(trainer, score):
    if trainer.done:
        return trainer
    trainer = replace(trainer, last_score=score)
    if score < trainer.setup.success_score:
        return replace(trainer, successes=0)
    successes = trainer.successes + 1
    if successes < trainer.setup.needed:
        return replace(trainer, successes=successes)
    if trainer.step_index == len(trainer.tempos) - 1:
        return replace(trainer, successes=successes, done=True)
    return replace(trainer, step_index=trainer.step_index + 1, successes=0)
