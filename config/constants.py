"""Constants, ad formats, and heuristic definitions."""

# Social Ad Specifications
AD_FORMATS = {
    "feed_square": {"width": 1080, "height": 1080, "aspect_ratio": "1:1"},
    "story_vertical": {"width": 1080, "height": 1920, "aspect_ratio": "9:16"},
    "landscape": {"width": 1200, "height": 628, "aspect_ratio": "1.91:1"}
}

# Edge-TTS Free High Quality Voices
NATURAL_VOICES = {
    "andrew_male": "en-US-AndrewMultilingualNeural",
    "brian_male": "en-US-BrianMultilingualNeural",
    "ava_female": "en-US-AvaMultilingualNeural",
    "emma_female": "en-US-EmmaMultilingualNeural",
    "sonia_female_uk": "en-GB-SoniaNeural",
    "ryan_male_uk": "en-GB-RyanNeural"
}

# David Ogilvy's 10 Core Ad Rules for Evaluator
OGILVY_EVALUATION_RULES = [
    "Headline must promise a benefit or solve a distinct pain point.",
    "Headline should mention the target audience or category clearly.",
    "Avoid generic adjectives (revolutionary, best); use specific proof points.",
    "Visual must tell a clear story in less than 2 seconds.",
    "High contrast between text overlay and background for readability.",
    "Clear, single call to action (CTA)."
]

