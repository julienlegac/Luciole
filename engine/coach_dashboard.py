"""Responsive manual craft rotation coach, matching the Professions dashboard.

The Figma frames show the common recipe picker, not the rotation form itself.
This view applies the established palette, typography and native controls to
existing coach behaviour without altering the solver or game integration.
"""
# SPDX-License-Identifier: GPL-3.0-only
from engine.professions_dashboard import CARD, BUTTON, SELECTED, LINE, GOLD, TEXT, MUTED
from engine.craft_macro import build_macro, macro_language, CLIENT_LANGUAGES, MAX_LINES

class CoachDashboard:
    def draw_coach_dashboard(self,compact):
        self.farm_boxes=[];self.farm_name_boxes=[]
        active=set()
        try:self._coach_dashboard_content(compact,active)
        finally:self.hide_tool_fields(active)

    def _coach_dashboard_content(self,compact,active):
        t=self.tool_t; w=self.W; bottom=self.H-self.footer_extra()-30
        small=bool(compact) or w<420 or bottom<430
        wide=w>=900 and not small
        l=10 if small else 12; r=w-l; span=r-l
        row=24 if small else 34; pad=4 if small else 12
        # Header shares the neutral Return affordance and click routing.
        title_y=48 if small else 76; bw=78 if small else 108
        self.dash_button(r-bw,title_y-row/2,r,title_y+row/2,t('macro_back') if self.craft_coach_view=='macro' else self.t('back'),'tool_macro_back' if self.craft_coach_view=='macro' else 'tool_gear_back' if self.craft_coach_view=='gear' else 'tool_back',size=11 if small else 12)
        self.dash_text(l,title_y,self.t('tool_craftcoach'),13 if small else 27,TEXT,True,width=span-bw-9)
        rec=self.current_tool_recipe()
        if rec is None:return
        try:
            from engine.craft_coach import recipe_stats
            stats=recipe_stats(rec.id)
        except (ImportError,ValueError):stats=None
        y=68 if small else 126 if wide else 105
        icon=18 if small else 32
        self.image_icon('item',rec.result,l+icon/2,y,icon)
        self.dash_text(l+icon+6,y,self.recipe_catalog.name(rec.result,self.language),12 if small else 18,GOLD,True,width=span-icon-8)
        if stats is None or stats.expert or stats.adjustable:
            self.dash_text(l,y+27,t('unavailable' if stats is None else 'coach_expert'),11,MUTED,width=span);return
        result=self.craft_coach_result
        if self.craft_coach_view=='macro':
            self._draw_macro_dashboard(l,r,y+icon/2,row,small,bottom)
            return
        if self.craft_coach_view=='gear':
            self._draw_gear_dashboard(l,r,y+icon/2,row,small,bottom)
            return
        editing=self.craft_coach_view=='input'
        final=result.steps[-1] if result and result.steps else None
        values=((t('coach_progress'),str(stats.difficulty) if editing or not result else f'{result.progress}/{stats.difficulty}'),
                (t('coach_quality'),str(stats.quality) if editing or not result else f'{result.quality}/{stats.quality}'),
                (t('coach_durability'),str(stats.durability) if editing or not result else f'{final.durability if final else stats.durability}/{stats.durability}'))
        y+=10 if small else 27; card_h=30 if small else 68 if wide else 54
        cw=(span-2*pad)/3
        for i,(label,val) in enumerate(values):
            x=l+i*(cw+pad)
            self.surface(x,y,x+cw,y+card_h,CARD,outline=LINE,radius=5 if small else 9)
            self.dash_text(x+pad,y+(8 if small else 15),label,9 if small else 11,MUTED,width=cw-pad*2)
            self.dash_text(x+pad,y+(22 if small else 44 if wide else 35),val,12 if small else 23,GOLD if i==1 else TEXT,True,width=cw-pad*2)
        y+=card_h+pad
        if editing:
            self.apply_live_craft_stats(rec)
            fields=(('craft_level','level_input',''),('craft_craftsmanship','craftsmanship',''),('craft_control','control',''),('craft_cp','cp',''),('craft_initial','initial','0'))
            cols=3 if w>=500 and not small else 2
            fw=(span-(cols-1)*pad)/cols
            cell_h=25 if small else 60 if wide else 48
            for i,(key,label,default) in enumerate(fields):
                x=l+(i%cols)*(fw+pad); yy=y+(i//cols)*(cell_h+pad)
                if small:
                    self.dash_text(x,yy+7,t(label),9,MUTED,width=fw-4)
                    fy=yy+13;fh=15
                else:
                    self.dash_text(x,yy+10,t(label),13,MUTED,width=fw-4)
                    fy=yy+24 if wide else yy+20;fh=30 if wide else 24
                self.surface(x,fy,x+fw,fy+fh,CARD,outline=LINE,radius=4)
                self.tool_field(key,default,x+3,fy+1,fw-6,active,height=fh-2,font_size=8 if small else 11)
            i=len(fields);x=l+(i%cols)*(fw+pad);yy=y+(i//cols)*(cell_h+pad)
            self.dash_button(x,yy+2,x+fw,yy+cell_h,'✓ '+t('manipulation') if self.craft_coach_manip else t('manipulation'),'tool_craft_manip',active=self.craft_coach_manip,size=9 if small else 12)
            y+=((len(fields)+1+cols-1)//cols)*(cell_h+pad)
            snap=getattr(self.reader.avatar,'craft_stats',None)
            live=bool(snap and snap[0]==rec.job==self.reader.avatar.job)
            token='craft_stats_live' if live and self.craft_live_source=='live' else 'craft_stats_edit' if self.craft_live_source=='edit' else 'craft_stats_saved' if self.craft_live_source in ('saved','live') else 'craft_stats_manual'
            # Keep controls available in compact mode, adjacent when live.
            refresh_w=90 if small else 155
            bx=r-refresh_w-pad if live else r
            self.dash_button(l,y,bx,y+row,t('calc'),'tool_craft_calc',active=True,size=11 if small else 13)
            if live:self.dash_button(r-refresh_w,y,r,y+row,t('craft_stats_refresh'),'tool_craft_refresh',size=10 if small else 12)
            y+=row+pad
            # Keep the source (manual, live or saved) separate from the deficits.
            errors=[]
            if getattr(self,"craft_validation_active",False):
                _,errors=self.craft_validation(rec,stats)
                self.tool_notice=errors[0] if errors else ""
                if not errors:self.craft_validation_active=False
            if errors:
                self.dash_text(l,y+4,t('coach_requirements'),10 if small else 13,'#ee8991',True,width=span)
                y+=13 if small else 18
                for error in errors:
                    self.dash_text(l,y+4,error,10 if small else 12,'#ee8991',True,width=span)
                    y+=13 if small else 18
                if self.craft_gear_request(rec,stats):
                    self.dash_button(l,y+6,r,y+6+row,t('gear'),'tool_gear_open',active=True,size=11 if small else 13)
                    y+=row+pad+6
            elif self.tool_notice:
                self.dash_text(l,y+4,self.tool_notice,9 if small else 12,GOLD,width=span)
                y+=13 if small else 18
            self.dash_text(l,y+4,t(token),9 if small else 12,GOLD if live else MUTED,width=span)
            self.dash_text(l,y+14,t('coach_trial'),9 if small else 12,MUTED,width=span)
            if not live and not small and y+43<=bottom:
                decoder=getattr(getattr(self.reader,'live',None),'decoder',None);diag=getattr(decoder,'craft_diagnostics',{})
                self.dash_text(l,y+39,t('craft_stats_diag',seen=diag.get('received',0),decoded=diag.get('decoded',0),unassigned=diag.get('unattributed',0)),10,MUTED,width=span)
            return
        self.dash_button(l,y,l+min(95,(span-8)/3),y+row,t('edit'),'tool_craft_edit',size=10 if small else 12)
        if self.craft_coach_busy:
            self.draw_loader(l+12,y+row+17,6)
            self.dash_text(l+24,y+row+17,t('coach_busy'),12,GOLD,width=span-24);return
        if result is None:
            self.dash_text(l,y+row+17,t('coach_no_plan'),12,MUTED,width=span);return
        copy='\n'.join(f'{i+1}. {step.label(self.language)}' for i,step in enumerate(result.steps))
        if result.complete and copy:
            macro=build_macro(result,macro_language(self.language))
            if macro:
                wing=(span-8)/3
                self.dash_button(l+wing+4,y,r-wing-4,y+row,t('coach_copy'),'tool_craft_copy',copy,size=9 if small else 12)
                self.dash_button(r-wing,y,r,y+row,(t('macro')+' ('+str(len(macro.blocks))+')') if len(macro.blocks)>1 else t('macro'),'tool_macro_open',active=True,size=10 if small else 12)
            else:self.dash_button(r-min(146,span*.52),y,r,y+row,t('coach_copy'),'tool_craft_copy',copy,active=True,size=10 if small else 12)
        y+=row+pad
        zero_final=result.complete and final and final.durability==0
        self.dash_text(l,y+6,t('coach_ready' if result.complete else 'coach_no_plan'),11 if small else 15,self.SUCCESS if result.complete else GOLD,True,width=span)
        y+=17 if small else 25
        self.dash_text(l,y+3,self.tool_notice or t('coach_trial'),9 if small else 12,MUTED,width=span)
        y+=13 if small else 20
        self.dash_text(l,y+3,t('coach_zero_final' if zero_final else 'coach_durability_rule'),9 if small else 12,self.SUCCESS if zero_final else MUTED,width=span)
        y+=14 if small else 22
        step_h=43 if small else 47
        cap=max(0,int((bottom-y)//step_h));self.farm_scroll=min(max(0,self.farm_scroll),max(0,len(result.steps)-max(1,cap)))
        for i,s in enumerate(result.steps[self.farm_scroll:self.farm_scroll+cap]):
            idx=self.farm_scroll+i;yy=y+i*step_h
            self.surface(l,yy,r-7,yy+step_h-3,CARD,outline=LINE,radius=6)
            self.dash_text(l+9,yy+(9 if small else 13),f'{idx+1:02d}',10 if small else 13,GOLD,True,width=25)
            self.dash_text(l+34,yy+(9 if small else 13),s.label(self.language),10 if small else 14,TEXT,True,width=span-48)
            prev=result.steps[idx-1].durability if idx else stats.durability
            data=f"{t('coach_progress')} {s.progress} · {t('coach_quality')} {s.quality} · {t('coach_durability')} {prev}→{s.durability} · {t('cp')} {s.cp}"
            color=self.SUCCESS if zero_final and idx==len(result.steps)-1 else MUTED
            if small:
                self.dash_text(l+9,yy+22,f"{t('coach_progress')} {s.progress} · {t('coach_quality')} {s.quality}",9,color,width=span-22)
                self.dash_text(l+9,yy+33,f"{t('coach_durability')} {prev}→{s.durability} · {t('cp')} {s.cp}",9,color,width=span-22)
            else:self.dash_text(l+9,yy+33,data,12,color,width=span-22)
        if cap:self.draw_scrollbar('farm_scroll',r-3,y,bottom,len(result.steps),cap)

    def _draw_gear_dashboard(self,l,r,recipe_bottom,row,small,bottom):
        from engine.craft_gear import book_name
        t=self.tool_t;span=r-l;g=4 if small else 8
        y=recipe_bottom+(10 if small else 16)
        self.dash_text(l,y,t('gear'),12 if small else 20,GOLD,True,width=span);y+=17 if small else 25
        for label in ('gear_intro','gear_warning','gear_scope'):
            self.dash_text(l,y,t(label),9 if small else 12,MUTED,width=span);y+=14 if small else 19
        choices=getattr(self,'craft_gear_choices',())
        if not choices:
            self.dash_text(l,y+8,t('gear_no_match' if getattr(self,'craft_gear_loaded',False) else 'gear_no_data'),10 if small else 13,GOLD,width=span)
            return
        height=154 if small else 166
        cap=max(1,int((bottom-y)//height))
        self.farm_scroll=min(max(0,self.farm_scroll),max(0,len(choices)-cap))
        for idx,item in enumerate(choices[self.farm_scroll:self.farm_scroll+cap]):
            yy=y+idx*height;right=r-7;left=l+8;content=right-left-6
            self.surface(l,yy,right,yy+height-4,CARD,outline=LINE,radius=6)
            self.image_icon('item',item.item,left+10,yy+13,20 if small else 24)
            name=self.recipe_catalog.name(item.item,self.language)
            self.dash_text(left+23,yy+12,name,10 if small else 14,GOLD,True,width=content-23)
            self.dash_text(left,yy+27,t('gear_'+item.slot)+' · '+t('gear_shared' if len(item.jobs)==8 else 'gear_job_specific'),9 if small else 11,MUTED,width=content)
            self.dash_text(left,yy+40,t('gear_level',level=item.level,ilvl=item.item_level),9 if small else 11,MUTED,width=content)
            sy=yy+53
            self.dash_text(left,sy,t('gear_stats',kind='NQ',c=item.base[0],q=item.base[1],cp=item.base[2]),9 if small else 11,TEXT,width=content);sy+=13
            if item.hq:
                self.dash_text(left,sy,t('gear_stats',kind='HQ',c=item.hq[0],q=item.hq[1],cp=item.hq[2]),9 if small else 11,GOLD,width=content);sy+=13
            if item.recipes:
                ident,job,level,book=item.recipes[0]
                craft=t('gear_craft',job=self.t('recipe_job_'+str(job)),level=level)
                label=book_name(book,self.language)
                self.dash_text(left,sy,craft,9 if small else 11,MUTED,width=content);sy+=13
                if label:self.dash_text(left,sy,label,9 if small else 11,MUTED,width=content);sy+=13
            if item.market:
                self.dash_text(left,sy,t('gear_market'),9 if small else 11,MUTED,width=content);sy+=13
            by=yy+height-26 if small else yy+height-29
            # Compact cards need the two distinct links beneath the acquisition labels.
            bw=(right-left-g-5)/2
            self.dash_button(left,by,left+bw,by+(20 if small else 24),t('gear_lodestone'),'tool_gear_item',item.item,size=9 if small else 11)
            if item.recipes:self.dash_button(left+bw+g,by,right-5,by+(20 if small else 24),t('gear_recipe'),'tool_gear_recipe',item.item,size=9 if small else 11)
        self.draw_scrollbar('farm_scroll',r-3,y,bottom,len(choices),cap)

    def _draw_macro_dashboard(self,l,r,recipe_bottom,row,small,bottom):
        t=self.tool_t;span=r-l;g=4 if small else 8
        language=self.craft_macro_language or macro_language(self.language)
        macro=build_macro(self.craft_coach_result,language)
        y=recipe_bottom+(10 if small else 16)
        if macro and len(macro.blocks)>1:
            self.dash_text(l,y,t('macro_needed',total=len(macro.blocks)),12 if small else 17,GOLD,True,width=span);y+=17 if small else 25
            self.dash_text(l,y,t('macro_order'),9 if small else 12,TEXT,True,width=span);y+=13 if small else 18
        self.dash_text(l,y,t('macro_lang'),10 if small else 13,MUTED,width=span)
        y+=10 if small else 20
        width=(span-3*g)/4
        for i,lang in enumerate(CLIENT_LANGUAGES):
            x=l+i*(width+g)
            self.dash_button(x,y,x+width,y+row,lang.upper(),'tool_macro_lang',lang,active=language==lang,size=10 if small else 12)
        y+=row+g
        if not macro:
            self.dash_text(l,y+6,t('macro_unavailable'),10,MUTED,width=span);return
        idx=max(0,min(len(macro.blocks)-1,self.craft_macro_block))
        self.craft_macro_block=idx
        line_w=min(span*.42,124)
        self.dash_text(l,y+5,t('macro_ps',used=macro.cp_used,available=macro.cp_available),10 if small else 13,GOLD,True,width=max(16,span-line_w-6))
        self.dash_text(r,y+5,t('macro_lines',used=len(macro.blocks[idx].splitlines()),limit=MAX_LINES),10 if small else 13,MUTED,True,'e',width=line_w)
        y+=12 if small else 20
        self.dash_text(l,y+4,t('macro_caveat'),9 if small else 11,MUTED,width=span)
        y+=12 if small else 20
        total=len(macro.blocks);copied=getattr(self,'craft_macro_copied',set())
        last=getattr(self,'craft_macro_last_copy',None)
        if total>1:
            self.dash_text(l,y+4,t('macro_paste_separate'),9 if small else 11,MUTED,width=span);y+=13 if small else 18
            # Explicit numbered tabs, not invisible previous/next arrows. A check
            # means copied only, never executed; language changes clear the marks.
            tab_w=(span-(total-1)*g)/total
            for i in range(total):
                x=l+i*(tab_w+g)
                label=f'{i+1}/{total}'+(' ✓' if i in copied else '')
                self.dash_button(x,y,x+tab_w,y+row,label,'tool_macro_block',i,active=i==idx,size=10 if small else 13)
            y+=row+g
        else:
            self.dash_text(l,y+row/2,t('macro_block',n=idx+1,total=total),11 if small else 14,TEXT,True,width=span)
            y+=row+g
        label=t('macro_copied_number' if idx in copied else 'macro_copy_number',n=idx+1,total=total)
        can_next=idx in copied and idx+1<total
        bx=l+(span-g)/2 if can_next else r
        self.dash_button(l,y,bx,y+row,label,'tool_macro_copy',active=True,size=10 if small else 13)
        if can_next:self.dash_button(bx+g,y,r,y+row,t('macro_copy_number',n=idx+2,total=total),'tool_macro_copy_next',size=10 if small else 13)
        y+=row+g
        if last is not None:
            self.dash_text(l,y+4,t('macro_copied_number',n=last+1,total=total),10 if small else 12,self.SUCCESS,True,width=span);y+=14 if small else 19
            if can_next:
                self.dash_text(l,y+4,t('macro_paste_next'),9 if small else 11,MUTED,width=span);y+=14 if small else 18
            elif total>1:
                self.dash_text(l,y+4,t('macro_copy_progress',copied=len(copied),total=total),9 if small else 11,MUTED,width=span);y+=14 if small else 18
        else:
            self.dash_text(l,y+4,t('macro_block',n=idx+1,total=total),10 if small else 12,MUTED,width=span);y+=14 if small else 18
        lines=macro.blocks[idx].splitlines()
        step=26 if small else 27
        cap=max(0,int((bottom-y)//step))
        self.farm_scroll=min(max(0,self.farm_scroll),max(0,len(lines)-max(1,cap)))
        for i,line in enumerate(lines[self.farm_scroll:self.farm_scroll+cap]):
            yy=y+i*step
            self.surface(l,yy,r-7,yy+step-2,CARD,outline=LINE,radius=5)
            self.canvas.create_text(l+6,yy+step/2,text=line,font=self.dash_font(9 if small else 12),fill=TEXT,width=span-20,anchor='w')
        if cap:self.draw_scrollbar('farm_scroll',r-3,y,bottom,len(lines),cap)
