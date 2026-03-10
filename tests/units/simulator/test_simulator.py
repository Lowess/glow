from glow import create_app, scheduler, strip_manager
from glow.colors import Color
from glow.simulator.state import frame_store
from glow.strips.stdout_strip import StdoutPixelStrip


def teardown_function():
    frame_store.reset()
    if scheduler.running:
        scheduler.remove_all_jobs()
        scheduler.shutdown(wait=False)


class TestSimulatorPixelStrip:
    def test_show_publishes_latest_frame(self):
        frame_store.reset()
        strip = StdoutPixelStrip(num=4, pin=10, brightness=200)
        strip.begin()

        strip.setPixelColor(0, Color(12, 34, 56))
        strip.setPixelColor(1, Color(90, 45, 120))
        strip.setBrightness(123)
        strip.show()

        frame = frame_store.get()

        assert frame["frame_id"] == 2
        assert frame["brightness"] == 123
        assert frame["pixels"][0] == [12, 34, 56]
        assert frame["pixels"][1] == [90, 45, 120]


class TestSimulatorStateEndpoint:
    def test_state_endpoint_exposes_topology_and_live_frame(self, monkeypatch):
        monkeypatch.setenv("GLOW_SIMULATOR_MODE", "web")
        app = create_app(enable_scheduler=False)

        with app.test_client() as client:
            initial = client.get("/simulator/state").get_json()

            assert initial["pixel_count"] == 251
            assert len(initial["boxes"]) == 8
            assert initial["boxes"][0]["id"] == "box-bottom-right"
            assert initial["strips"][0]["box_id"] == "box-bottom-right"
            assert initial["strips"][0]["path"] == "u"
            assert initial["strips"][0]["edge"] == "bottom"
            assert initial["strips"][0]["reverse"] is True

            strip_manager.strips[0].render()
            updated = client.get("/simulator/state").get_json()

            assert updated["frame_id"] > initial["frame_id"]
            assert len(updated["pixels"]) == updated["pixel_count"]
            assert any(pixel != [0, 0, 0] for pixel in updated["pixels"])
