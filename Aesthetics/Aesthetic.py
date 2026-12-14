# --- 1. THE BASES (Colour Pallet, Fonts, Text Styles) ---
from PyQt6.QtGui import QColor, QFont
colour_pallet = {
    "C_BLACK" : "#000000",
    "C_NAVY" : "#000208", # Scrollbars
    "C_WHITE" : "#fcfcfc", # Primary Text
    "C_SLATE" : "#a4a7b0", # Placeholder
    "C_POLICE" : "#1626d9", # Action Buttons
    "C_PURPLE" : "#7f00ff", # Results
    "C_CYAN" : "#3fe0e0", # Result Highlight
    "C_CRIMSON" : "#e31d12", # Errors / Destructive
    "C_EMERALD" : "#04cf29", # Success / History
    "C_EMERALD_SHADER" : "#4ea05d",
    "C_YELLOW" : "#e0e00d", # Operators / Warning
    "C_ORCHID" : "#ba37bd", # Delete
    "C_ROYAL_BLUE" : "#4012e6", # Brackets
    "C_NEON_PINK" : "#ea00d9",
    "C_DARK_BLUE" : "#091833",
    "C_NEON_PINK_PURPLE" : "#fd00ff",
    "C_BOLD_CYAN" : "#0abdc6",
    "C_BRIGHT_PINK" : "#ff0677",
    "C_DIMMED": "#555555",
    "C_SOFT_RED": "#ff4444",
    "C_DARKER_BG": "#050505",
    "C_DARKEST_BG": "#080808",
    "C_BORDER_333": "#333333",
    "C_BORDER_222": "#222222",
    "C_BORDER_111": "#111111",
    "C_BG_1A1A1A": "#1a1a1a",
    "C_BG_2B2B2B": "#2b2b2b",
    "C_CYBER_YELLOW": "#f3e600",
    "C_CYBER_PINK": "#ff003c",
    "C_CYBER_BLUE": "#00f0ff",
    "C_CYBER_PURPLE": "#9d00ff",
    "C_CYBER_DARK": "#0d0221"
}

font_styles = {
    "primary": "'Inter', 'Roboto', 'Segoe UI', sans-serif",
    "monospace": "'JetBrains Mono', 'Fira Code', 'Consolas', monospace",
    "secondary": "'Roboto', 'Inter', sans-serif"
}

text_styles = {
    "bold": "font-weight: bold;",
    "italic": "font-style: italic;",
    "underline": "text-decoration: underline;",
    "dash": "border-bottom: 1px dashed;",
    "uppercase": "text-transform: uppercase;",
}

"""For reference:
QColor(base_accent).lighter(120).name()
QColor(colour_pallet['C_POLICE']).lighter(120).name()
QColor(colour_pallet['C_POLICE']).darker(120).name()"""


# --- 2. BUTTON DESIGN DICTIONARY ---

# Default Buttons (Blue - Police Blue)
button_designs = {
    "shaded": {
        "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {colour_pallet['C_POLICE']}, stop:1 #08126b); border-bottom: 3px solid #050a4d;",
        "hover": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {QColor(colour_pallet['C_POLICE']).lighter(130).name()}, stop:1 {QColor(colour_pallet['C_POLICE']).lighter(120).name()}); border-bottom: 3px solid #0d1680;",
        "pressed": f"background-color: {QColor(colour_pallet['C_POLICE']).darker(120).name()}; border-bottom: 1px solid #050a4d; padding-top: 12px; padding-bottom: 8px;"
    },
    "non_shaded": {
        "normal": f"background-color: {colour_pallet['C_POLICE']}; border: 1px solid #333;",
        "hover": "background-color: #2b3bf0; border: 1px solid #333;",
        "pressed": f"background-color: {QColor(colour_pallet['C_POLICE']).darker(120).name()}; border: 1px solid #333; padding-top: 11px; padding-bottom: 9px;"
    }
}

# Customised Buttons (Emerald, Crimson, Yellow, Orchid)
customised_buttons = {
    "emerald": {
        "shaded": {
            "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {colour_pallet['C_EMERALD']}, stop:1 {colour_pallet['C_EMERALD_SHADER']}); border-bottom: 3px solid #015c12;",
            "hover": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #05f531, stop:1 {QColor(colour_pallet['C_EMERALD']).lighter(140).name()}); border-bottom: 3px solid #015c12;",
            "pressed": f"background-color: {QColor(colour_pallet['C_EMERALD']).darker(120).name()}; border-bottom: 1px solid #015c12; padding-top: 12px; padding-bottom: 8px;"
        },
        "lower_border_shade": "#015c12"
    },
    "crimson": {
        "shaded": {
            "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {colour_pallet['C_CRIMSON']}, stop:1 #800000); border-bottom: 3px solid #600000;",
            "hover": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff3326, stop:1 {colour_pallet['C_CRIMSON']}); border-bottom: 3px solid #600000;",
            "pressed": f"background-color: {QColor(colour_pallet['C_CRIMSON']).darker(120).name()}; border-bottom: 1px solid #600000; padding-top: 12px; padding-bottom: 8px;"
        },
        "lower_border_shade": "#600000"
    },
    "yellow": {
        "shaded": {
            "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {colour_pallet['C_YELLOW']}, stop:1 #a3a309); border-bottom: 3px solid #7a7a07;",
            "hover": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffff1a, stop:1 {colour_pallet['C_YELLOW']}); border-bottom: 3px solid #a3a309;",
            "pressed": f"background-color: {QColor(colour_pallet['C_YELLOW']).darker(120).name()}; border-bottom: 1px solid #7a7a07; padding-top: 12px; padding-bottom: 8px;"
        },
        "lower_border_shade": "#7a7a07"
    },
    "orchid": {
        "shaded": {
            "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {colour_pallet['C_ORCHID']}, stop:1 #7a247d); border-bottom: 3px solid #5a1a5c;",
            "hover": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #d13ed4, stop:1 {colour_pallet['C_ORCHID']}); border-bottom: 3px solid #7a247d;",
            "pressed": f"background-color: {QColor(colour_pallet['C_ORCHID']).darker(120).name()}; border-bottom: 1px solid #5a1a5c; padding-top: 12px; padding-bottom: 8px;"
        },
        "lower_border_shade": "#5a1a5c"
    },
    "cyan": {
        "shaded": {
            "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {colour_pallet['C_CYAN']}, stop:1 {colour_pallet['C_BOLD_CYAN']}); border-bottom: 3px solid #08838a;",
            "hover": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #5fffff, stop:1 {colour_pallet['C_CYAN']}); border-bottom: 3px solid #08838a;",
            "pressed": f"background-color: {QColor(colour_pallet['C_CYAN']).darker(120).name()}; border-bottom: 1px solid #08838a; padding-top: 12px; padding-bottom: 8px;"
        },
        "lower_border_shade": "#08838a"
    }
}

# --- 3. OTHER STYLISTIC ELEMENTS ---

stylistic_elements = {
    "window": {
        "main_background": f"{colour_pallet['C_BLACK']}",
        "content_background": f"{colour_pallet['C_BLACK']}",
        "header_background": f"{colour_pallet['C_BG_1A1A1A']}",
        "header_selected": f"{colour_pallet['C_BG_2B2B2B']}",
        "border_color": f"{colour_pallet['C_BORDER_333']}"
    },
    "tabs": {
        "header_background": f"{colour_pallet['C_BG_1A1A1A']}",
        "header_selected_background": f"{colour_pallet['C_BG_2B2B2B']}",
        "header_hover_background": f"{colour_pallet['C_BORDER_333']}",
        "active_indicator_cyan": f"{colour_pallet['C_CYAN']}",
        "active_indicator_emerald": f"{colour_pallet['C_EMERALD']}",
        "active_indicator_crimson": f"{colour_pallet['C_CRIMSON']}",
        "border_radius": "8px"
    },
    "inputs": {
        "field_background": f"{colour_pallet['C_DARKER_BG']}",
        "field_background_focus": f"{colour_pallet['C_DARKEST_BG']}",
        "field_border": f"1px solid {colour_pallet['C_BORDER_333']}",
        "field_border_222": f"1px solid {colour_pallet['C_BORDER_222']}",
        "field_border_radius": "4px",
        "selection_background": f"{colour_pallet['C_POLICE']}",
        "placeholder_text": f"{colour_pallet['C_SLATE']}"
    },
    "dropdowns": {
        "arrow_color": "#555",
        "border_radius": "8px"
    }
}

# --- 4. THEMES ---

themes = {
    "Argentum_Terminal_Dark": {
        "pallet": colour_pallet,
        "fonts": font_styles,
        "text": text_styles,
        "buttons": button_designs,
        "custom_buttons": customised_buttons,
        "elements": stylistic_elements,
        "name": "Argentum Default (Dark Terminal)"
    },
    "Cyberpunk_2077": {
        "pallet": {
            **colour_pallet,
            "C_BLACK": "#0d0221",
            "C_WHITE": "#00f0ff",
            "C_SLATE": "#9d00ff",
            "C_POLICE": "#ff003c",
            "C_PURPLE": "#9d00ff",
            "C_CYAN": "#00f0ff",
            "C_YELLOW": "#f3e600",
            "C_DARKER_BG": "#1a0833",
            "C_DARKEST_BG": "#0d0221",
            "C_BG_1A1A1A": "#260b4d",
            "C_BG_2B2B2B": "#3a0d7a",
            "C_BORDER_333": "#ff003c"
        },
        "fonts": font_styles,
        "text": text_styles,
        "buttons": {
            "shaded": {
                "normal": f"background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff003c, stop:1 #b3002b); border: 1px solid #00f0ff;",
                "hover": f"background-color: #ff3363; border: 1px solid #f3e600;",
                "pressed": f"background-color: #b3002b; border: 1px solid #00f0ff; padding-top: 12px;"
            },
            "non_shaded": {
                "normal": "background-color: #ff003c; border: 1px solid #00f0ff;",
                "hover": "background-color: #ff3363; border: 1px solid #f3e600;",
                "pressed": "background-color: #b3002b; border: 1px solid #00f0ff;"
            }
        },
        "custom_buttons": customised_buttons,
        "elements": {
            **stylistic_elements,
            "window": {
                "main_background": "#0d0221",
                "content_background": "#0d0221",
                "header_background": "#260b4d",
                "header_selected": "#3a0d7a",
                "border_color": "#ff003c"
            },
            "tabs": {
                **stylistic_elements["tabs"],
                "header_background": "#260b4d",
                "header_selected_background": "#3a0d7a",
                "active_indicator_cyan": "#f3e600"
            }
        },
        "name": "Night City (Cyberpunk)"
    }
}


# Guide to setting up tabs:
"""
Add a new method in ArgentumGUI (e.g., def init_new_tab(self):).
Create a QWidget, set up a layout, add widgets, and return it.
Example skeleton:

     def init_new_tab(self):
         widget = QWidget()
         layout = QVBoxLayout()
         
         # Add your widgets here (e.g., labels, buttons, inputs)
         label = QLabel("Welcome to the new tab!")
         layout.addWidget(label)
         
         button = QPushButton("Do Something")
         button.clicked.connect(self.some_action)  # Connect to a method
         layout.addWidget(button)
         
         widget.setLayout(layout)
         return widget
         
2) In the setup_ui method, after the existing addTab calls, add:
   self.tabs.addTab(self.init_new_tab(), "New Tab")      
   
*  Choose a position: Use insertTab if you want it in a specific spot (e.g., self.tabs.insertTab(2, self.init_new_tab(), "New Tab"))      
"""