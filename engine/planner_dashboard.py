"""Responsive artisan picker and craft plan, using the native shared UI shell."""
# SPDX-License-Identifier: GPL-3.0-only
from engine.craft_plan import build_plan
from engine.gathering import JOB_CODES
from engine.professions_dashboard import CARD, LINE, GOLD, MUTED, TEXT, SELECTED

PLANNER_I18N={
    "planner_picker_title":("Planifier & Coach artisanat","Plan & Craft coach","Planen & Handwerkscoach","製作計画・コーチ"),
    "planner_picker_intro":("Choisissez un métier pour planifier une recette.","Choose a profession to plan a recipe.","Wähle einen Beruf, um ein Rezept zu planen.","製作するレシピのクラスを選択。"),
    "planner_picker_tip":("Sélectionnez un métier pour choisir votre recette.","Select a profession to choose your recipe.","Wähle einen Beruf für dein Rezept.","クラスを選択してレシピを選ぶ。"),
}


def picker_geometry(width,height,wide=False,compact=False):
    left=8 if compact else 12;right=width-left
    columns=4 if wide else 2
    gap=4 if compact else 12
    top=97 if compact else 172
    rh=26 if compact else 142 if wide else min(86,max(48,(height-45-top-3*gap)//4))
    cw=(right-left-gap*(columns-1))/columns
    return [(left+(i%columns)*(cw+gap),top+(i//columns)*(rh+gap),cw,rh) for i in range(8)]


class PlannerDashboard:
    def _plan_back(self,x,y,right,bottom,action):
        self.dash_button(x,y,right,bottom,self.t("back"),action,size=10 if not getattr(self,"shell_content_offset",0) else 12)

    def _plan_world(self):
        world_id=self.market.worlds.get(self.farm_world)
        dc=next((k for k,ids in self.market.centers.items() if world_id is not None and world_id in ids),"")
        return self.farm_world+(" · "+dc if dc else "") if self.farm_world else self.t("farm_pick_world")

    def draw_tool_recipe_picker(self,compact):
        """The Figma 27:136, 27:221, 27:305 artisan-only picker."""
        w,h=self.W,self.H;t=self.t
        small=not bool(getattr(self,"shell_content_offset",0));wide=getattr(self,"shell_content_offset",0)>=200
        left=8 if small else 12;right=w-left;span=right-left
        title=t("planner_picker_title")
        self.hide_tool_fields()
        if small:
            self.dash_text(left,44,"‹ "+t("tab_farm")+" / "+title,11,MUTED,width=span-66)
            self.breadcrumb_boxes.append(("farm_home",left,35,right-66,53))
            self.dash_button(right-60,34,right,56,self.tool_t("home"),"farm_home",size=10)
            self.dash_text(left,65,self._plan_world(),11,MUTED,width=span-68)
            self.farm_boxes.append(("world",None,left,55,right-66,75))
            self._plan_back(right-60,58,right,80,"recipe_back")
        else:
            self.dash_text(left,49,t("tab_farm")+" / "+title,12,MUTED,width=span-180)
            self.breadcrumb_boxes.append(("farm_home",left,39,left+max(80,self.dash_font(12).measure(t("tab_farm"))),59))
            self.dash_text(right,47,self._plan_world(),12,MUTED,anchor="e",width=170)
            self.farm_boxes.append(("world",None,right-175,35,right,56))
            self.dash_text(left,78,title,34 if wide else 26,TEXT,True,width=span-180)
            self.dash_text(left,110,t("planner_picker_intro"),13,MUTED,width=span)
            self.dash_button(right-166,62,right-88,94,self.tool_t("home"),"farm_home",size=12)
            self._plan_back(right-80,62,right,94,"recipe_back")
            self.dash_text(left,149,t("catalog_craft"),11,GOLD,True,width=span-85)
            self.dash_text(right,149,t("catalog_count",n=8),11,MUTED,anchor="e",width=85)
        cells=picker_geometry(w,h,wide,small)
        for job,(x,y,cw,rh) in zip(range(8,16),cells):
            self.surface(x,y,x+cw,y+rh,CARD,outline=LINE,radius=5 if small else 8)
            icon=46 if wide else 34 if not small else 18
            ix=x+14 if not small else x+4;iy=y+14 if wide else y+(rh-icon)/2
            self.surface(ix,iy,ix+icon,iy+icon,SELECTED,radius=5)
            if not self.image_icon("job",JOB_CODES[job],ix+icon/2,iy+icon/2,icon-4):
                if ("job",JOB_CODES[job]) in self.icons.pending:self.draw_loader(ix+icon/2,iy+icon/2,4 if small else 7)
            name=t("recipe_job_"+str(job));nx=x+14 if wide else ix+icon+6
            self.dash_text(nx,y+89 if wide else y+rh/2 if small else y+rh*.36,name,18 if wide else 14 if not small else 10,TEXT,True,width=x+cw-nx-18)
            if not small:self.dash_text(nx,y+114 if wide else y+rh*.69,t("catalog_view_recipes"),11,MUTED,width=x+cw-nx-20)
            self.dash_text(x+cw-12,y+rh/2 if not wide else y+rh-27,"›",15 if not small else 12,GOLD,anchor="center")
            self.farm_boxes.append(("recipe_job",job,x,y,x+cw,y+rh));self.farm_name_boxes.append((name,x,y,x+cw,y+rh))
        end=max(y+rh for x,y,cw,rh in cells)
        if small:self.dash_text(left,end+13,t("catalog_count",n=8),10,MUTED,width=span)
        elif end+60<h:self.dash_text(left,h-54,t("planner_picker_tip"),12,MUTED,width=span)

    def draw_planner_dashboard(self,compact):
        """Actual plan: retain editable batch/fee/stock fields and market estimates."""
        w=self.W;h=self.H-self.footer_extra();small=not bool(getattr(self,"shell_content_offset",0))
        left=8 if small else 12;right=w-left;span=right-left;active=set();r=self.current_tool_recipe()
        if not r:self.hide_tool_fields();return
        self.dash_text(left,49,self.t("tool_planner"),14 if small else 26,TEXT,True,width=span-78)
        self._plan_back(right-70,37,right,61 if small else 67,"tool_back")
        self.dash_text(left,72,self._plan_world(),11,MUTED,width=span-65)
        self.farm_boxes.append(("world",None,left,63,right-65,82))
        self.image_icon("item",r.result,left+15,97,26)
        name=self.recipe_catalog.name(r.result,self.language)
        self.dash_text(left+34,97,name,13 if small else 20,TEXT,True,width=span-100)
        if r.hq:self.dash_button(right-54,86,right,110,self.plan_quality,"tool_plan_quality",active=True,size=11)
        y=119;gap=5 if small else 12;cw=(span-2*gap)/3
        for i,(key,label,default) in enumerate((("plan_qty","desired",r.quantity),("plan_buy","buyfee",5),("plan_sell","sellfee",5))):
            x=left+i*(cw+gap)
            self.dash_text(x,y+7,self.tool_t(label),10 if small else 12,MUTED,width=cw)
            self.surface(x,y+18,x+cw,y+42,CARD,outline=LINE,radius=5)
            self.tool_field(key,default,x+3,y+21,cw-6,active,height=18,font_size=9)
        try:
            qty=self.tool_integer("plan_qty",r.quantity,1,99999);buyer=self.tool_percent("plan_buy",5);seller=self.tool_percent("plan_sell",5)
            prices={};owned={}
            for item,_ in r.ingredients:
                q=None if item in self.recipe_catalog.untradeable else self.market.request(self.farm_world,item,"NQ")
                prices[item,"NQ"]=q.ask if q else None
                try:owned[item]=self.tool_integer("own_"+str(item),0,0,999999)
                except ValueError:owned[item]=0
            result=None if r.result in self.recipe_catalog.untradeable else self.market.request(self.farm_world,r.result,self.plan_quality)
            prices[r.result,self.plan_quality]=result.mean if result else None
            plan=build_plan(r,self.recipe_catalog,prices,qty,owned=owned,result_quality=self.plan_quality,buyer_fee=buyer,seller_fee=seller)
        except (ValueError,TypeError,OverflowError):
            self.dash_text(left,180,self.tool_t("invalid"),12,GOLD,width=span);self.hide_tool_fields(active);return
        self.dash_text(left,177,self.tool_t("plan_batch",crafts=plan.crafts,produced=plan.produced,surplus=plan.surplus),11,MUTED,width=span)
        positive=self.SUCCESS if plan.economic_margin is not None and plan.economic_margin>=0 else self.DANGER if plan.economic_margin is not None else MUTED
        metrics=(("plan_expense",plan.cash_cost,TEXT),("plan_revenue",plan.net_revenue,GOLD),("plan_profit",plan.economic_margin,positive))
        for i,(label,n,color) in enumerate(metrics):self.dash_detail_card(left+i*(cw+gap),190,cw,47 if small else 62,self.tool_t(label),self.tool_money(n),color,small)
        top=246 if small else 262
        self.dash_text(left,top,self.tool_t("plan_cashprofit")+" : "+self.tool_money(plan.cash_margin),11,TEXT,width=span)
        self.dash_text(left,top+15,self.tool_notice or self.tool_t("plan_note"),10,MUTED,width=span)
        top+=34
        copy="\n".join(f"{line.to_buy} x {self.recipe_catalog.name(line.item,self.language)}" for line in plan.lines if line.to_buy)
        self.dash_text(left,top+11,self.tool_t("plan_materials"),11,GOLD,True,width=span-105)
        if copy:self.dash_button(right-99,top,right,top+22,self.tool_t("plan_copy"),"tool_plan_copy",copy,size=10)
        top+=26
        xs=[left,left+span*.43,left+span*.60,left+span*.79,right]
        self.surface(left,top,right,top+24,CARD,radius=5)
        for j,label in enumerate((self.t("farm_resource"),self.tool_t("plan_need"),self.tool_t("plan_stock"),self.tool_t("plan_buy"))):
            self.dash_text(xs[j]+5 if j==0 else (xs[j]+xs[j+1])/2,top+12,label,10,MUTED,True,anchor="w" if j==0 else "center",width=xs[j+1]-xs[j]-8)
        row_top=top+27;step=35 if small or h<620 else 46;cap=max(0,(h-31-row_top)//step)
        self.farm_scroll=min(self.farm_scroll,max(0,len(plan.lines)-max(1,cap)))
        for i,line in enumerate(plan.lines[self.farm_scroll:self.farm_scroll+cap]):
            yy=row_top+i*step;name=self.recipe_catalog.name(line.item,self.language)
            self.surface(left,yy,right,yy+step-3,CARD,radius=5)
            self.image_icon("item",line.item,left+12,yy+(step-3)/2,19)
            status=self.tool_t("plan_"+("miss" if line.status=="unpriced" else line.status)) if line.status!="priced" else self.tool_money(line.estimated_cost)
            self.dash_text(left+25,yy+10,name,11,TEXT,True,width=xs[1]-left-29)
            self.dash_text(left+25,yy+23,status,10,MUTED,width=xs[1]-left-29)
            self.dash_text((xs[1]+xs[2])/2,yy+(step-3)/2,line.required,11,TEXT,anchor="center",width=xs[2]-xs[1]-6)
            self.tool_field("own_"+str(line.item),0,xs[2]+3,yy+(step-20)/2,xs[3]-xs[2]-6,active,height=20)
            self.dash_text((xs[3]+xs[4])/2,yy+(step-3)/2,line.to_buy,11,GOLD,True,anchor="center",width=xs[4]-xs[3]-6)
            self.farm_name_boxes.append((name+" · "+status,left,yy,xs[1],yy+step-3))
        if cap:self.draw_scrollbar("farm_scroll",w-6,row_top,h-30,len(plan.lines),cap)
        self.hide_tool_fields(active)
