"""Run one Fast-RUA simulated episode, changing only this process's Episode class."""
from replan_hook import attach_from_env


def main():
    from rua_harness.benches import run
    from rua_harness.runtime import episode
    base = episode.Episode

    class ResearchEpisode(base):
        def run(self):
            attach_from_env(self)
            return super().run()

    episode.Episode = ResearchEpisode
    try:
        return run.main()
    finally:
        episode.Episode = base


if __name__ == "__main__":
    raise SystemExit(main())
