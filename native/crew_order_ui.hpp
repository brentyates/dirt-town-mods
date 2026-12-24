#pragma once
// Dispatch UI. Draw from the last site snapshot, never a live machine pointer.
void pin(Point p,const char* label,ImU32 colour) {
    ImVec2 s;
    if (!screen(p.x,p.y+.12f,p.z,s)) return;
    auto* dl=ImGui::GetBackgroundDrawList();
    dl->AddCircleFilled(s,7,IM_COL32_BLACK);
    dl->AddCircleFilled(s,5,colour);
    auto size=ImGui::CalcTextSize(label);
    dl->AddRectFilled({s.x+9,s.y-12},{s.x+19+size.x,s.y+size.y-6},IM_COL32(10,16,20,235),3);
    dl->AddText({s.x+14,s.y-9},colour,label);
}

void line(Point a,Point b,ImU32 colour) {
    ImVec2 x,y;
    if (screen(a.x,a.y+.12f,a.z,x) && screen(b.x,b.y+.12f,b.z,y))
        ImGui::GetBackgroundDrawList()->AddLine(x,y,colour,2);
}

void chooseWorker(Candidate& who,int type,const char* role) {
    char label[96];
    auto name=[&](int i) {
        snprintf(label,sizeof label,"%s  /  %s #%d",employee(i),g_mach[i].kind,i);
        return label;
    };
    if (ImGui::BeginCombo(role,eligible(who,type) ? name(who.slot) : "No available operator")) {
        for (int i=0;i<g_nmach;++i) {
            Candidate c{i,g_mach[i].m};
            if (eligible(c,type) && ImGui::Selectable(name(i),who.slot==i)) who=c;
        }
        ImGui::EndCombo();
    }
}

void quickPanel() {
    ImGui::SeparatorText(draft.pile ? "Move this pile" : "Haul for me");
    if (ImGui::Button("Cancel")) { g_view=0; draft={}; return; }
    if (draft.count) {
        ImGui::SameLine();
        if (ImGui::Button("Undo point")) {
            --draft.count;
            draft.warning=nullptr;
            draft.clicked=draft.replan=false;
        }
    }
    constexpr ImU32 yellow=IM_COL32(255,209,89,255),mint=IM_COL32(130,255,190,255);
    if (draft.count && draft.pile) pin(draft.source,"Pile",yellow);
    if (draft.count==1 && !draft.pile) pin(draft.source,"Load here",yellow);
    if (draft.count<2) {
        ImGui::TextWrapped("%s",draft.count ? "2 / Click the ground where the load should land." :
            draft.pile ? "1 / Click the top of a pile. The loader will work within 4 m of that point." :
                         "1 / Click where you want the truck bed while you load it.");
        ImGui::TextDisabled("Option toggles camera and pointer");
        if (draft.warning) ImGui::TextWrapped("%s",draft.warning);
        if (g_free && !draft.clicked && ImGui::IsMouseClicked(ImGuiMouseButton_Left) &&
            !ImGui::IsWindowHovered(ImGuiHoveredFlags_AnyWindow) && !ImGui::IsAnyItemActive() &&
            !ImGui::IsPopupOpen(nullptr,ImGuiPopupFlags_AnyPopup)) {
            auto m=ImGui::GetMousePos();
            float xy[]={m.x,m.y};
            draft.clicked=ml_screen_ray(xy,draft.ray.eye,draft.ray.unit)!=0;
            draft.warning=draft.clicked ? nullptr : "Camera unavailable. Try another angle.";
        }
        return;
    }
    if (draft.replan) return;
    const auto& p=draft.plan;
    pin(draft.target,"Dump",mint);
    if (!p.error) {
        pin(p.pickup,"Load",yellow);
        line(p.pickup,p.pickupCab,yellow);
        line(p.dump,p.dumpCab,mint);
        pin(p.pickupCab,"Cab",yellow);
        pin(p.dumpCab,"Cab",mint);
        if (draft.pile) {
            Point centre=draft.source;
            centre.y=p.floor;
            for (int i=0;i<prairie::crew::sides;++i)
                line(prairie::crew::edge(centre,i),prairie::crew::edge(centre,i+1),yellow);
            ImGui::TextWrapped("Loader targets an 8 m circle, down to its highest rim (%.2f m below your point). Check bucket and clearance.",draft.source.y-p.floor);
        }
        ImGui::Text("Load to dump   %.0f m   /   8 t per trip",dxz(p.pickup.x,p.pickup.z,p.dump.x,p.dump.z));
        chooseWorker(draft.truck,M_HAULER,"Driver");
        if (draft.pile) chooseWorker(draft.loader,M_LOADER,"Loader");
        ImGui::Checkbox("Repeat trips",&draft.repeat);
    }
    if (draft.pile && ImGui::Button("Use opposite side for truck")) {
        draft.flip=!draft.flip;
        draft.replan=true;
        return;
    }
    if (const char* why=pending()) ImGui::TextWrapped("%s",why);
    else if (ImGui::Button(draft.repeat ? "Start shuttle" : "Send for one load")) sendOrder();
}

void orderRow(int k) {
    auto& o=orders[k];
    ImGui::Separator();
    ImGui::TextColored(gold,"%s    /    %s",jobs[k].name,o.repeat ? "Shuttle" : "One load");
    if (o.stopped) ImGui::TextWrapped("%s",o.stopped);
    else {
        if (ImGui::SmallButton(jobs[k].paused ? "Resume" : "Pause"))
            setOrder(k,jobs[k].paused ? RUNNING : PAUSED);
        ImGui::SameLine();
    }
    if (ImGui::SmallButton("End order")) { removeOrder(k); return; }
    if (auto* truck=assignedTo(k)) workerLine(*truck);
    if (auto* loader=assignedTo(partner(k))) workerLine(*loader);
}
