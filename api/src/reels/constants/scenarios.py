"""Demo scenario data for `reels seed-scenarios` (Local / Development / Testing). Always `[Claude QA]`."""

QA_PREFIX = "[Claude QA]"
QA_PAGE_NAME = f"{QA_PREFIX} Thrissur Bakes"
QA_PAGE_SLUG = "claude-qa-thrissur-bakes"
QA_REVIEWER_EMAIL = "qa-reviewer@example.test"
QA_REVIEWER_NAME = f"{QA_PREFIX} Reviewer"
QA_REVIEWER_PASSWORD = "qa-reviewer-password"  # demo account on throw-away databases only
QA_PAGE_PROFILE = {
    "about": "Home bakery in Thrissur, custom cakes and Kerala snacks",
    "audience": "Young families in Thrissur, 22-40",
    "tone": "warm, playful, conversational Malayalam",
    "allow_manglish_words": True,
    "brand": {"primary": "#C2410C", "secondary": "#FEF3C7", "font": "Manjari"},
    "voice": {"name": "Thara", "default_emotion": "happy", "style": None},
    "content_pillars": ["offers", "behind the scenes", "recipes"],
    "reel_length_sec": {"min": 20, "max": 40},
}
# (weekday 0=Monday, hour, minute)
QA_SLOTS = ((0, 19, 30), (2, 19, 30), (4, 19, 30))
QA_PLAN_ITEMS = (
    (
        "Plum cake season",
        "Sell Christmas orders",
        "Ever tasted a plum cake baked in a clay oven?",
        30,
        "offers",
    ),
    ("Behind the oven", "Show the craft", "5 a.m. in a Thrissur bakery", 25, "behind the scenes"),
    ("Unniyappam in 60 seconds", "Teach a recipe", "Why is your unniyappam hard?", 35, "recipes"),
)

QA_PLAN_ITEM_FIRST_DAY_OFFSET = 7  # plan items are planned a week out, one more day each
QA_AGENT_PLAN_ITEMS = ("Weekend special", "Eid hampers")  # the first is already used
QA_AGENT_PLAN_ITEM_LENGTH_SEC = 30
QA_REEL_DAY_OFFSET = 3  # reels span from three days ago onwards, one status per day
