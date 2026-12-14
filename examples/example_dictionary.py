colour_pallet = {
    "C_BLACK": "#000000",
    "C_NAVY": "#000208",
    "C_WHITE": "#fcfcfc",
    "C_POLICE": "#1626d9",
    "C_CYAN": "#3fe0e0",
    "C_DARK_BLUE": "#091833",
    "C_NEON_PINK": "#ea00d9",
    "C_BOLD_CYAN": "#0abdc6",
    # ... rest of your colors
}

# 2. The Font Registry
font_styles = {
    "system_sans": "Segoe UI",  # Modern Windows default
    "system_mono": "Consolas",  # Good for math/code
    "custom_retro": "Press Start 2P",  # Assuming you loaded this via QFontDatabase
    "custom_cyber": "Orbitron"  # Assuming you loaded this via QFontDatabase
}

# 3. The Theme Engine (The Nested Dictionary)
themes = {
    "default_dark": {
        "bg_main": colour_pallet["C_BLACK"],
        "bg_secondary": colour_pallet["C_NAVY"],
        "text_primary": colour_pallet["C_WHITE"],
        "accent": colour_pallet["C_POLICE"],
        "font_main": font_styles["system_sans"],
        "font_math": font_styles["system_mono"]
    },

    "cyberpunk": {
        "bg_main": colour_pallet["C_DARK_BLUE"],
        "bg_secondary": colour_pallet["C_BLACK"],
        "text_primary": colour_pallet["C_CYAN"],
        "accent": colour_pallet["C_NEON_PINK"],
        "font_main": font_styles["custom_cyber"],
        "font_math": font_styles["system_mono"]
    },

    "retro_terminal": {
        "bg_main": colour_pallet["C_BLACK"],
        "bg_secondary": colour_pallet["C_BLACK"],
        "text_primary": colour_pallet["C_EMERALD"],  # Classic green text
        "accent": colour_pallet["C_EMERALD"],
        "font_main": font_styles["custom_retro"],
        "font_math": font_styles["custom_retro"]
    }
}