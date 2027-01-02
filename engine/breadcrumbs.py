"""Clickable ancestor navigation for nested Luciole views."""
# SPDX-License-Identifier: GPL-3.0-only
import re

BREADCRUMB_I18N={
    "crumb_comparison":("Comparaison","Comparison","Vergleich","比較"),
    "crumb_raid_report":("Rapport","Report","Bericht","レポート"),
    "crumb_recipe":("Fiche","Details","Details","詳細"),
    "crumb_rotation":("Rotation","Rotation","Rotation","回し"),
    "crumb_battle":("Combat","Battle","Kampf","戦闘"),
    "crumb_player":("Joueur","Player","Spieler","プレイヤー"),
    "crumb_review":("Analyse","Review","Analyse","分析"),
}


class BreadcrumbUI:
    def farm_trail(self):
        if not (self.recipe_open or self.farm_compare):
            return []
        t=self.t
        trail=[(t("tab_farm"),"farm_home")]
        if self.farm_compare:
            item,quality,old_name=self.farm_compare
            old_name=re.sub(r"^(?:HQ|NQ|COL\s*\?)\s+","",old_name)
            item_name=self.farm_item_label(item,old_name)
            if item_name==t("item_number",id=item) and old_name:item_name=old_name
            if not self.farm_ingredient_back:return trail+[(item_name,None)]
        if getattr(self,"farm_from_leveling",False):
            trail=[(t("tab_leveling"),"farm_leveling")]
        elif self.farm_tool=="opportunities" or self.farm_tool_from_op:
            trail.append((t("tool_opportunities"),"farm_opportunities"))
            if self.farm_tool=="opportunities":return trail
        else:
            purpose=self.farm_recipe_purpose
            trail.append((t("tool_"+purpose) if purpose else t("recipe_library"),"farm_picker"))
            if self.recipe_job is not None:
                trail.append((t("recipe_job_"+str(self.recipe_job)),"farm_job"))
        if self.recipe_id is not None:
            catalog=self.resource_catalog if self.recipe_category=="gather" else self.recipe_catalog
            recipe=catalog.recipes.get(self.recipe_id) if catalog else None
            name=catalog.name(recipe.result,self.language) if recipe else t("crumb_recipe")
            trail.append((name,"farm_recipe"))
        if self.farm_tool and not self.farm_recipe_purpose:
            trail.append((t("tool_"+self.farm_tool),"farm_tool_input"))
        if self.farm_tool=="craftcoach" and self.craft_coach_view in ("result","macro"):
            trail.append((t("crumb_rotation"),"farm_rotation" if self.craft_coach_view=="macro" else None))
            if self.craft_coach_view=="macro":trail.append((t("tool_macro"),None))
        if self.farm_tool=="craftcoach" and self.craft_coach_view=="gear":trail.append((t("tool_gear"),None))
        if self.farm_compare:
            trail.append((item_name,None))
        return trail

    def history_trail(self):
        if not (self.coach_open or self.history_id is not None or self.coach_return):
            return []
        t=self.t
        trail=[(t("history_title"),"history_root")]
        if self.coach_open or self.coach_return:
            trail.append(("Coach","history_coach"))
            if self.coach_open:
                if self.coach_choose:trail.append((t("coach_character"),None))
                return trail
        if self.history_id is not None:
            data=self.reader.history.get(self.history_id)
            title=self.zone_label(data.get("zone_id"),data["zone"]) if data else t("crumb_battle")
            if self.coach_return:
                trail.append((title,"history_report"))
                if not getattr(self,"coach_report",True):
                    trail.append((t("coach_stats_button"),None))
            else:
                trail.append((title,"history_battle"))
                if getattr(self,"history_mvp_open",False):trail.append(("MVP",None))
                elif getattr(self,"raid_report_open",False):trail.append((t("crumb_raid_report"),None))
                elif self.history_actor is not None:
                    v=next((x for x in (data or {}).get("actors",[]) if x["id"]==self.history_actor),None)
                    trail.append((self.actor_label(v["name"],v.get("npc_id")) if v else t("crumb_player"),None))
        return trail

    def combat_trail(self,session):
        trail=[(self.t("tab_combat"),"combat_root")]
        if self.mode:
            keys=("TOP","DPS","TANK","HEAL","COMP","MVP")
            trail.append((self.t("mode_"+keys[self.mode]),"combat_ranking"))
        name=session.names.get(self.detail_key) if session else None
        trail.append((self.actor_label(name) if name else self.t("crumb_player"),None))
        return trail

    def breadcrumb_action(self,action):
        if action=="farm_home":
            self.reset_farm_navigation()
        elif action=="farm_leveling":
            self.reset_farm_navigation();self.mode=7
        elif action=="farm_rotation":
            self.craft_coach_view="result";self.farm_scroll=0;self.tool_notice=""
        elif action in ("farm_picker","farm_job","farm_recipe","farm_tool_input","farm_opportunities"):
            # A jump changes only navigation, not tracked quantities, favorites, or filters.
            self.farm_compare=None;self.farm_ingredient_back=None;self.recipe_open=True
            self.farm_scroll=0;self.craft_coach_token=None
            self.hide_tool_fields()
            if action=="farm_opportunities":
                self.farm_tool="opportunities";self.farm_tool_from_op=False
                self.farm_recipe_purpose=None;self.recipe_id=None
            elif action in ("farm_picker","farm_job"):
                self.farm_tool=None;self.recipe_id=None
                if action=="farm_picker":
                    self.recipe_job=None;self.recipe_query="";self.recipe_expanded.clear();self.recipe_group_query=None
            elif action=="farm_tool_input" or (action=="farm_recipe" and self.farm_recipe_purpose):
                self.craft_coach_view="input"
            elif action=="farm_recipe":
                self.farm_tool=None
        elif action in ("history_root","history_coach","history_battle","history_report"):
            self.history_offset=0;self.coach_choose=False;self.raid_report_open=False;self.history_mvp_open=False
            if action=="history_report":
                self.coach_report=True
            elif action=="history_battle":
                self.history_actor=None
            else:
                self.history_id=None;self.history_actor=None;self.coach_return=False
                self.coach_open=action=="history_coach"
        elif action in ("combat_root","combat_ranking"):
            self.detail_key=None;self.detail_session=None;self.detail_scroll=0
            if action=="combat_root":self.mode=0
        self.draw()

    def breadcrumb_layout(self,trail,y):
        """Wrap instead of dropping parents at compact widths."""
        rows=[];x=12;right=self.W-12;line=0
        f=self.font(8,True)
        for i,(label,action) in enumerate(trail):
            width=min(right-12,max(24,f.measure(str(label))+12))
            separator=12 if x>12 else 0
            if x+separator+width>right and x>12:
                x=12;line+=1;separator=0
            x+=separator
            rows.append((str(label),action if i<len(trail)-1 else None,x,y+line*23,x+width,y+line*23+21,separator))
            x+=width
        return rows,(line+1)*23+4

    def draw_breadcrumb_section(self,trail,y,draw,kind):
        if len(trail)<2:
            draw();return
        c=self.canvas
        cells,offset=self.breadcrumb_layout(trail,y)
        before=set(c.find_all());height=self.H
        self.H=height-offset
        try:draw()
        finally:self.H=height
        for ident in set(c.find_all())-before:c.move(ident,0,offset)
        def shift(box):
            *prefix,x1,y1,x2,y2=box
            return (*prefix,x1,y1+offset,x2,y2+offset)
        if kind=="farm":
            self.farm_boxes=[shift(b) for b in self.farm_boxes]
            self.farm_name_boxes=[shift(b) for b in self.farm_name_boxes]
            self.sale_points=[(x,yy+offset,*rest) for x,yy,*rest in self.sale_points]
            widgets=[e for e,_ in self.tool_fields.values()]
            if self.recipe_entry:widgets.append(self.recipe_entry)
            for widget in widgets:
                info=widget.place_info()
                if info:widget.place_configure(y=int(info["y"])+offset)
        elif kind=="history":
            self.history_boxes=[shift(b) for b in self.history_boxes]
        elif kind=="detail" and self.detail_back:
            self.detail_back=shift(self.detail_back)
        self.scrollbars=[(key,x1,y1+offset,x2,y2+offset,ty+offset,th,m) for key,x1,y1,x2,y2,ty,th,m in self.scrollbars]
        for label,action,x1,y1,x2,y2,sep in cells:
            if sep:self.text(x1-6,(y1+y2)/2,"›",self.MUTED,9,False,"center")
            self.surface(x1,y1,x2,y2,self.CARD if action else self.SELECTED,radius=4)
            self.text((x1+x2)/2,(y1+y2)/2,self.fit(label,x2-x1-8,8,True),self.GOLD if action else self.TEXT,8,True,"center")
            if action:self.breadcrumb_boxes.append((action,x1,y1,x2,y2))
