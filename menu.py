import arcade
from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIManager

class PauseMenuView(arcade.View):
    def __init__(self, game_view: arcade.View) -> None:
        super().__init__()
        self.game_view = game_view
        self.ui = UIManager()
        anchor = UIAnchorLayout()
        box = UIBoxLayout(vertical = True, space_between=16)
        
        title = UILabel(
            text = "PAUSE",
            font_size=32,
            text_color=(240, 240, 240),
        )
        resume_btn = UIFlatButton(text="Continue", width = 240, height = 48)
        restart_btn = UIFlatButton(text="Restart", width=240, height=48)
        exit_btn = UIFlatButton(text="Exit", width=240, height=48)
        
        resume_btn.on_click = self._on_resume
        restart_btn.on_click = self._on_restart
        exit_btn.on_click = self._on_exit
        
        box.add(title)
        box.add(resume_btn)
        box.add(restart_btn)
        box.add(exit_btn)
        
        anchor.add(child = box, anchor_x="center", anchor_y="center")
        self.ui.add(anchor)
        
    def on_show_view(self) -> None:
        self.ui.enable()
        
    def on_hide_view(self) -> None:
        self.ui.disable
        
    def on_draw(self) -> None:
        self.clear()
        arcade.set_background_color((20, 22, 30))
        self.ui.draw()
    
    def on_key_press(self, key: int, modifiers: int) -> None:
        if key == arcade.key.ESCAPE:
            self.window.show_view(self.game_view)
            
    def _on_resume(self, event: arcade.gui.UIOnClickEvent) -> None:
        self.window.show_view(self.game_view)
        
    def _on_restart(self, event: arcade.gui.UIOnClickEvent) -> None:
        gv = self.game_view
        gv.mark.hp = gv.mark.stats.max_hp
        gv.sylvia.hp = gv.sylvia.stats.max_hp
        gv.load_level(gv.current_level_index)
        self.window.show_view(gv)
        
    def _on_exit(self, event: arcade.gui.UIOnClickEvent) -> None:
        arcade.exit()    