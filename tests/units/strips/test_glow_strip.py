import logging

from glow.colors import palette

logger = logging.getLogger(__name__)


class TestGlowStrip:
    def test_init(self, gstrip):
        # display the glow strip
        logger.info(f"{gstrip}")

        # loop over pixel to ensure they match the given pattern
        for p in gstrip._strip.getPixels():
            logger.info(p)
            logger.info(palette["red"])
