const API = "/api";
const pageNames = {
  dashboard: ["Dashboard", "OVERVIEW"],
  members: ["Members", "MEMBERS"], trainers: ["Trainers", "TRAINERS"],
  workouts: ["Workout Plans", "WORKOUT PLANS"], attendance: ["Attendance", "ATTENDANCE"],
  diets: ["Diet Plans", "DIET PLANS"], memberDiets: ["Member Diet", "MEMBER DIET"],
  equipment: ["Equipment", "EQUIPMENT"], schedules: ["Trainer Schedule", "TRAINER SCHEDULE"]
};
const configs = {
  members: { endpoint:"members", description:"Manage gym members and membership details.", columns:[["member_id","ID"],["full_name","Full name"],["email","Email"],["phone","Phone"],["membership_type","Membership"],["membership_end","Expiry"],["status","Status"]], fields:[["full_name","Full name","text",true],["email","Email","email"],["phone","Phone","text"],["gender","Gender","select",false,["Male","Female","Other"]],["join_date","Join date","date"],["membership_type","Membership type","select",false,["Monthly","Quarterly","Half-yearly","Yearly"]],["membership_end","Membership end","date"],["status","Status","select",false,["Active","Inactive"]]]},
  trainers: {endpoint:"trainers",description:"Manage trainer profiles and specializations.",columns:[["trainer_id","ID"],["trainer_name","Trainer"],["email","Email"],["phone","Phone"],["specialization","Specialization"],["experience","Experience (years)"],["status","Status"]],fields:[["trainer_name","Trainer name","text",true],["email","Email","email"],["phone","Phone","text"],["specialization","Specialization","text"],["experience","Experience (years)","number"],["status","Status","select",false,["Active","Inactive"]]]},
  workouts:{endpoint:"workouts",description:"Create and maintain member workout plans.",columns:[["workout_plan_id","ID"],["title","Title"],["trainer_id","Trainer ID"],["goal","Goal"],["difficulty_level","Difficulty"],["description","Description"]],fields:[["title","Plan title","text",true],["trainer_id","Trainer ID","number"],["goal","Goal","text"],["difficulty_level","Difficulty","select",false,["Beginner","Intermediate","Advanced"]],["description","Description","textarea"]]},
  attendance:{endpoint:"attendance",description:"Track member check-ins and check-outs.",columns:[["attendance_id","ID"],["member_id","Member ID"],["visit_date","Visit date"],["in_time","Check in"],["out_time","Check out"],["status","Status"]],fields:[["member_id","Member ID","number",true],["visit_date","Visit date","date",true],["in_time","Check-in time","time"],["out_time","Check-out time","time"],["status","Status","select",false,["Present","Absent","Late"]]]},
  diets:{endpoint:"diets",description:"Manage available nutrition and diet plans.",columns:[["diet_plan_id","ID"],["plan_name","Plan name"],["goal","Goal"],["daily_calories","Daily calories"],["description","Description"]],fields:[["plan_name","Plan name","text",true],["goal","Goal","text"],["daily_calories","Daily calories","number"],["description","Description","textarea"]]},
  memberDiets:{endpoint:"memberDiets",description:"Assign diet plans to gym members.",columns:[["member_diet_id","ID"],["member_id","Member ID"],["diet_plan_id","Diet plan ID"],["start_date","Start date"],["notes","Notes"]],fields:[["member_id","Member ID","number",true],["diet_plan_id","Diet plan ID","number",true],["start_date","Start date","date"],["notes","Notes","textarea"]]},
  equipment:{endpoint:"equipment",description:"Track gym equipment and maintenance condition.",columns:[["equipment_id","ID"],["equipment_name","Equipment"],["category","Category"],["purchase_date","Purchase date"],["last_maintenance_date","Last maintenance"],["condition_status","Condition"],["notes","Notes"]],fields:[["equipment_name","Equipment name","text",true],["category","Category","select",false,["cardio","strength","free_weights","accessories"]],["purchase_date","Purchase date","date"],["last_maintenance_date","Last maintenance date","date"],["condition_status","Condition","select",false,["operational","maintenance_due","out_of_service"]],["notes","Notes","textarea"]]},
  schedules:{endpoint:"schedules",description:"Schedule trainer sessions and activities.",columns:[["schedule_id","ID"],["trainer_id","Trainer ID"],["schedule_date","Date"],["start_time","Start time"],["end_time","End time"],["activity","Activity"]],fields:[["trainer_id","Trainer ID","number",true],["schedule_date","Date","date",true],["start_time","Start time","time"],["end_time","End time","time"],["activity","Activity","text"]]}
};
let currentPage="dashboard", rows=[], editingId=null;

const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function request(url, options={}) {
  const response = await fetch(API + url, {headers:{"Content-Type":"application/json"},...options});
  const data = await response.json().catch(()=>({}));
  if(!response.ok) throw new Error(data.error || "Request failed");
  return data;
}
function toast(message){$("toast").textContent=message;$("toast").classList.add("show");setTimeout(()=>$("toast").classList.remove("show"),2400)}
function showPage(page){
  currentPage=page;
  document.querySelectorAll(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.page===page));
  $("dashboardPage").classList.toggle("active",page==="dashboard");
  $("resourcePage").classList.toggle("active",page!=="dashboard");
  $("pageTitle").textContent=pageNames[page][0];$("crumb").textContent=pageNames[page][1];
  $("sidebar").classList.remove("open");
  if(page==="dashboard")loadDashboard();else loadResource(page);
}
async function loadDashboard(){
  try{
    const d=await request("/dashboard");
    $("totalMembers").textContent=d.totalMembers;$("totalTrainers").textContent=d.totalTrainers;
    $("todayAttendance").textContent=d.todayAttendance;$("operationalEquipment").textContent=d.operationalEquipment;
    $("recentAttendance").innerHTML=d.recentAttendance.length?d.recentAttendance.map(r=>`<tr><td><strong>${esc(r.full_name)}</strong></td><td>${esc(r.visit_date)}</td><td>${esc(r.in_time||"—")}</td><td>${esc(r.out_time||"—")}</td><td><span class="badge ${r.status==="Present"?"":"warn"}">${esc(r.status)}</span></td></tr>`).join(""):`<tr><td colspan="5" class="empty">No attendance records yet.</td></tr>`;
  }catch(e){toast(e.message);$("recentAttendance").innerHTML='<tr><td colspan="5" class="empty">Unable to load dashboard. Check backend and database.</td></tr>'}
}
async function loadResource(page){
  const c=configs[page];$("pageDescription").textContent=c.description;
  $("searchInput").value="";
  try{rows=await request("/"+c.endpoint);renderTable()}
  catch(e){rows=[];renderTable(e.message)}
}
function renderTable(error=""){
  const c=configs[currentPage];$("tableHead").innerHTML="<tr>"+c.columns.map(col=>`<th>${esc(col[1].toUpperCase())}</th>`).join("")+"<th>ACTIONS</th></tr>";
  const query=$("searchInput").value.toLowerCase();
  const filtered=rows.filter(row=>JSON.stringify(row).toLowerCase().includes(query));
  $("recordCount").textContent=`${filtered.length} record${filtered.length===1?"":"s"}`;
  $("tableBody").innerHTML=error?`<tr><td colspan="${c.columns.length+1}" class="empty">${esc(error)}</td></tr>`:filtered.length?filtered.map(row=>{
    const id=row[c.columns[0][0]];
    return `<tr>${c.columns.map(([key])=>`<td>${key==="status"||key==="condition_status"?`<span class="badge ${String(row[key]).toLowerCase().includes("due")||String(row[key]).toLowerCase()==="inactive"?"warn":""}">${esc(row[key])}</span>`:esc(row[key]??"—")}</td>`).join("")}<td><button class="row-action" data-edit="${esc(id)}">Edit</button><button class="row-action" data-delete="${esc(id)}">Delete</button></td></tr>`;
  }).join(""):`<tr><td colspan="${c.columns.length+1}" class="empty">No records found. Click “Add New” to create one.</td></tr>`;
}
function openModal(row=null){
  const c=configs[currentPage];editingId=row?row[c.columns[0][0]]:null;
  $("modalTitle").textContent=row?"Edit record":"Add "+pageNames[currentPage][0].replace(/s$/,"");
  $("formError").textContent="";
  $("formFields").innerHTML=c.fields.map(([name,label,type,required,options])=>{
    let control="";
    if(type==="select")control=`<select id="field_${name}" ${required?"required":""}><option value="">Select ${esc(label)}</option>${options.map(o=>`<option value="${esc(o)}">${esc(o)}</option>`).join("")}</select>`;
    else if(type==="textarea")control=`<textarea id="field_${name}">${esc(row?.[name]??"")}</textarea>`;
    else control=`<input id="field_${name}" type="${type}" value="${esc(row?.[name]??"")}" ${required?"required":""} ${type==="number"?"min='0'":""}>`;
    return `<div class="field ${type==="textarea"?"full":""}"><label for="field_${name}">${esc(label)}${required?" *":""}</label>${control}</div>`;
  }).join("");
  c.fields.forEach(([name])=>{const el=$("field_"+name);if(el&&row&&row[name]!=null)el.value=String(row[name]).slice(0, typeIsDate(el.type)?10:1000)});
  $("modal").classList.add("show");
}
function typeIsDate(type){return type==="date"}
function closeModal(){$("modal").classList.remove("show")}
async function saveRecord(event){
  event.preventDefault();const c=configs[currentPage],payload={};
  c.fields.forEach(([name])=>{const el=$("field_"+name);payload[name]=el.value.trim()});
  try{
    await request("/"+c.endpoint+(editingId!==null?"/"+editingId:""),{method:editingId!==null?"PUT":"POST",body:JSON.stringify(payload)});
    closeModal();toast(editingId!==null?"Record updated successfully":"Record added successfully");await loadResource(currentPage);
  }catch(e){$("formError").textContent=e.message}
}
async function deleteRecord(id){
  if(!confirm("Are you sure you want to delete this record?"))return;
  try{await request("/"+configs[currentPage].endpoint+"/"+id,{method:"DELETE"});toast("Record deleted");await loadResource(currentPage)}
  catch(e){toast(e.message)}
}
document.querySelectorAll(".nav-item").forEach(b=>b.addEventListener("click",()=>showPage(b.dataset.page)));
document.querySelectorAll("[data-goto]").forEach(b=>b.addEventListener("click",()=>showPage(b.dataset.goto)));
$("addBtn").addEventListener("click",()=>openModal());
$("closeModal").addEventListener("click",closeModal);$("cancelBtn").addEventListener("click",closeModal);
$("recordForm").addEventListener("submit",saveRecord);
$("searchInput").addEventListener("input",()=>renderTable());
$("tableBody").addEventListener("click",e=>{
  const edit=e.target.closest("[data-edit]"),del=e.target.closest("[data-delete]");
  if(edit){const row=rows.find(r=>String(r[configs[currentPage].columns[0][0]])===edit.dataset.edit);if(row)openModal(row)}
  if(del)deleteRecord(del.dataset.delete);
});
$("refreshBtn").addEventListener("click",()=>currentPage==="dashboard"?loadDashboard():loadResource(currentPage));
$("menuToggle").addEventListener("click",()=>$("sidebar").classList.toggle("open"));
$("todayDate").textContent=new Intl.DateTimeFormat("en-IN",{weekday:"short",day:"2-digit",month:"short",year:"numeric"}).format(new Date());
showPage("dashboard");
