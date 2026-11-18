### 1280x800
| case | fact | before | after |
|---|---|---|---|
| fresh | default_focus | `1` | `1` |
| fresh | hover_row4 | `{"focus_before": 1, "focus_after": 1, "moved": false, "state_changed": false, "click_events": 0}` | `{"focus_before": 1, "focus_after": 4, "moved": true, "state_changed": false, "click_events": 0}` |
| fresh | keyboard_after_hover | `{"from": 1, "after_up": 7, "after_rest": 7, "one_row_up": true}` | `{"from": 4, "after_up": 3, "after_rest": 3, "one_row_up": true}` |
| fresh | click_settings | `{"opened": true, "click_events": 2, "state_changes": 1}` | `{"opened": true, "click_events": 2, "state_changes": 1}` |
| fresh | cycles | `{"count": 10, "focus_returns": [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], "node_counts": [95], "all_returned_to_credits": true, "errors": false}` | `{"count": 10, "focus_returns": [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], "node_counts": [95], "all_returned_to_credits": true, "disturbed_by_pointer": [], "errors": false}` |
| fresh | confirm_mash | `{"presses": 6, "new_states": ["SETTINGS"]}` | `{"presses": 6, "new_states": ["SETTINGS"]}` |
| series | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| series | confirm_to_race_loading | `{"inputs": 1, "first_action": "champ_resume:metal", "seconds": 0.224}` | `{"inputs": 1, "first_action": "champ_resume:metal", "seconds": 0.223}` |
| roster | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| roster | first_row_confirm | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` | `{"command": "play", "new_states": ["TRACK_SELECT"], "stayed_on_menu": false}` |
| roster | input_after_refusal | `{"focus_before": 1, "focus_after_down": 1, "moved": false}` | `null` |
| roster | hub_confirm | `null` | `{"new_states": [], "state_after": "CHAMPIONSHIP_SETUP"}` |
| tracks | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| tracks | first_row_confirm | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` | `{"command": "play", "new_states": ["TRACK_SELECT"], "stayed_on_menu": false}` |
| quit | *enter on QUIT* | `{"exited": true, "seconds": 0.35}` | `{"alive": true, "dialog_shown": true, "focus": 1, "default_is_no": true}` |
| quit | yes_quits | `not run` | `{"exited": true, "seconds": 0.39}` |
| hover-assists | hover_assists | `{"screen": "ASSISTS", "buttons": 3, "target": 2, "target_label": "[TRACK GUIDANCE]", "focus_before": 1, "focus_after": 1, "moved": false, "hover_events": 0, "state_changed": false}` | `{"screen": "ASSISTS", "buttons": 3, "target": 2, "target_label": "[TRACK GUIDANCE]", "focus_before": 1, "focus_after": 2, "moved": true, "hover_events": 3, "state_changed": false}` |
| hover-pause | hover_pause | `{"screen": "PAUSE", "target": 4, "target_command": "track_select", "focus_before": 1, "focus_after": 1, "moved": false, "hover_events": 0, "state_changed": false}` | `{"screen": "PAUSE", "target": 4, "target_command": "track_select", "focus_before": 1, "focus_after": 4, "moved": true, "hover_events": 3, "state_changed": false}` |
| hover-track_select | hover_track_select | `{"screen": "TRACK_SELECT", "buttons": 2, "target": 2, "target_label": "[BACK]", "focus_before": 1, "focus_after": 1, "moved": false, "hover_events": 0, "state_changed": false}` | `{"screen": "TRACK_SELECT", "buttons": 2, "target": 2, "target_label": "[BACK]", "focus_before": 1, "focus_after": 1, "moved": false, "hover_events": 0, "state_changed": false}` |
| hover-settings | hover_settings | `{"screen": "SETTINGS", "buttons": 19, "target": 1, "target_label": "[AUDIO]", "focus_before": 7, "focus_after": 7, "moved": false, "hover_events": 0, "state_changed": false}` | `{"screen": "SETTINGS", "buttons": 19, "target": 1, "target_label": "[AUDIO]", "focus_before": 7, "focus_after": 7, "moved": false, "hover_events": 0, "state_changed": false}` |
| savefail | first_row_confirm | `not run` | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` |
| savefail | input_after_refusal | `not run` | `{"focus_before": 1, "focus_after_down": 2, "moved": true}` |
| timing | median | `0.224` | `0.224` |
| timing-reduced | median | `0.23` | `0.078` |

### 1280x720
| case | fact | before | after |
|---|---|---|---|
| fresh | default_focus | `1` | `1` |
| fresh | hover_row4 | `{"focus_before": 1, "focus_after": 1, "moved": false, "state_changed": false, "click_events": 0}` | `{"focus_before": 1, "focus_after": 4, "moved": true, "state_changed": false, "click_events": 0}` |
| fresh | keyboard_after_hover | `{"from": 1, "after_up": 7, "after_rest": 7, "one_row_up": true}` | `{"from": 4, "after_up": 3, "after_rest": 3, "one_row_up": true}` |
| fresh | click_settings | `{"opened": true, "click_events": 2, "state_changes": 1}` | `{"opened": true, "click_events": 2, "state_changes": 1}` |
| fresh | cycles | `{"count": 10, "focus_returns": [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], "node_counts": [95], "all_returned_to_credits": true, "errors": false}` | `{"count": 10, "focus_returns": [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], "node_counts": [95], "all_returned_to_credits": true, "disturbed_by_pointer": [], "errors": false}` |
| fresh | confirm_mash | `{"presses": 6, "new_states": ["SETTINGS"]}` | `{"presses": 6, "new_states": ["SETTINGS"]}` |
| series | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| series | confirm_to_race_loading | `{"inputs": 1, "first_action": "champ_resume:metal", "seconds": 0.229}` | `{"inputs": 1, "first_action": "champ_resume:metal", "seconds": 0.227}` |
| roster | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| roster | first_row_confirm | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` | `{"command": "play", "new_states": ["TRACK_SELECT"], "stayed_on_menu": false}` |
| roster | input_after_refusal | `{"focus_before": 1, "focus_after_down": 1, "moved": false}` | `null` |
| roster | hub_confirm | `null` | `{"new_states": [], "state_after": "CHAMPIONSHIP_SETUP"}` |
| tracks | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| tracks | first_row_confirm | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` | `{"command": "play", "new_states": ["TRACK_SELECT"], "stayed_on_menu": false}` |
| quit | *enter on QUIT* | `not run` | `{"alive": true, "dialog_shown": true, "focus": 1, "default_is_no": true}` |
| quit | yes_quits | `not run` | `{"exited": true, "seconds": 0.35}` |
| hover-assists | hover_assists | `not run` | `{"screen": "ASSISTS", "buttons": 3, "target": 2, "target_label": "[TRACK GUIDANCE]", "focus_before": 1, "focus_after": 2, "moved": true, "hover_events": 3, "state_changed": false}` |
| hover-pause | hover_pause | `not run` | `{"screen": "PAUSE", "target": 4, "target_command": "track_select", "focus_before": 1, "focus_after": 4, "moved": true, "hover_events": 3, "state_changed": false}` |
| hover-track_select | hover_track_select | `not run` | `{"screen": "TRACK_SELECT", "buttons": 2, "target": 2, "target_label": "[BACK]", "focus_before": 1, "focus_after": 1, "moved": false, "hover_events": 0, "state_changed": false}` |
| hover-settings | hover_settings | `not run` | `{"screen": "SETTINGS", "buttons": 19, "target": 1, "target_label": "[AUDIO]", "focus_before": 7, "focus_after": 7, "moved": false, "hover_events": 0, "state_changed": false}` |
| savefail | first_row_confirm | `not run` | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` |
| savefail | input_after_refusal | `not run` | `{"focus_before": 1, "focus_after_down": 2, "moved": true}` |
| timing | median | `0.224` | `0.224` |
| timing-reduced | median | `0.229` | `0.079` |

### 1920x1080
| case | fact | before | after |
|---|---|---|---|
| fresh | default_focus | `1` | `1` |
| fresh | hover_row4 | `{"focus_before": 1, "focus_after": 1, "moved": false, "state_changed": false, "click_events": 0}` | `{"focus_before": 1, "focus_after": 4, "moved": true, "state_changed": false, "click_events": 0}` |
| fresh | keyboard_after_hover | `{"from": 1, "after_up": 7, "after_rest": 7, "one_row_up": true}` | `{"from": 4, "after_up": 3, "after_rest": 3, "one_row_up": true}` |
| fresh | click_settings | `{"opened": true, "click_events": 2, "state_changes": 1}` | `{"opened": true, "click_events": 2, "state_changes": 1}` |
| fresh | cycles | `{"count": 10, "focus_returns": [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], "node_counts": [95], "all_returned_to_credits": true, "errors": false}` | `{"count": 10, "focus_returns": [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], "node_counts": [95], "all_returned_to_credits": true, "disturbed_by_pointer": [], "errors": false}` |
| fresh | confirm_mash | `{"presses": 6, "new_states": ["SETTINGS"]}` | `{"presses": 6, "new_states": ["SETTINGS"]}` |
| series | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| series | confirm_to_race_loading | `{"inputs": 1, "first_action": "champ_resume:metal", "seconds": 0.224}` | `{"inputs": 1, "first_action": "champ_resume:metal", "seconds": 0.224}` |
| roster | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| roster | first_row_confirm | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` | `{"command": "play", "new_states": ["TRACK_SELECT"], "stayed_on_menu": false}` |
| roster | input_after_refusal | `{"focus_before": 1, "focus_after_down": 1, "moved": false}` | `null` |
| roster | hub_confirm | `null` | `{"new_states": [], "state_after": "CHAMPIONSHIP_SETUP"}` |
| tracks | actions | `["champ_resume:metal", "play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` | `["play", "championship", "career", "coop_lobby", "settings", "credits", "quit"]` |
| tracks | first_row_confirm | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` | `{"command": "play", "new_states": ["TRACK_SELECT"], "stayed_on_menu": false}` |
| quit | *enter on QUIT* | `not run` | `{"alive": true, "dialog_shown": true, "focus": 1, "default_is_no": true}` |
| quit | yes_quits | `not run` | `{"exited": true, "seconds": 0.39}` |
| hover-assists | hover_assists | `not run` | `{"screen": "ASSISTS", "buttons": 3, "target": 2, "target_label": "[TRACK GUIDANCE]", "focus_before": 1, "focus_after": 2, "moved": true, "hover_events": 3, "state_changed": false}` |
| hover-pause | hover_pause | `not run` | `{"screen": "PAUSE", "target": 4, "target_command": "track_select", "focus_before": 1, "focus_after": 4, "moved": true, "hover_events": 3, "state_changed": false}` |
| hover-track_select | hover_track_select | `not run` | `{"screen": "TRACK_SELECT", "buttons": 2, "target": 2, "target_label": "[BACK]", "focus_before": 1, "focus_after": 1, "moved": false, "hover_events": 0, "state_changed": false}` |
| hover-settings | hover_settings | `not run` | `{"screen": "SETTINGS", "buttons": 19, "target": 1, "target_label": "[AUDIO]", "focus_before": 7, "focus_after": 7, "moved": false, "hover_events": 0, "state_changed": false}` |
| savefail | first_row_confirm | `not run` | `{"command": "champ_resume:metal", "new_states": [], "stayed_on_menu": true}` |
| savefail | input_after_refusal | `not run` | `{"focus_before": 1, "focus_after_down": 2, "moved": true}` |
| timing | median | `0.224` | `0.225` |
| timing-reduced | median | `0.229` | `0.078` |

