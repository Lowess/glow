from glow.colors import palette
from glow.effects.chase_effect import ChaseEffect


class TestChaseEffect:
    def test_chase_moves_across_shared_strip(self, monkeypatch):
        monkeypatch.setattr("glow.effects.chase_effect.time.monotonic", lambda: 4.0)

        left = ChaseEffect(
            name="chase",
            colors=[palette["cyan"]],
            width=3,
            speed=1,
            clockwise=True,
        )
        right = ChaseEffect(
            name="chase",
            colors=[palette["cyan"]],
            width=3,
            speed=1,
            clockwise=True,
        )

        left.set_context(strip_start=0, strip_stop=5, total_pixels=10)
        right.set_context(strip_start=5, strip_stop=10, total_pixels=10)

        left_pixels, _ = left.apply([palette["none"]] * 5)
        right_pixels, _ = right.apply([palette["none"]] * 5)

        assert left_pixels == [
            palette["none"],
            palette["none"],
            palette["none"],
            palette["none"],
            palette["cyan"],
        ]
        assert right_pixels == [
            palette["cyan"],
            palette["cyan"],
            palette["none"],
            palette["none"],
            palette["none"],
        ]
