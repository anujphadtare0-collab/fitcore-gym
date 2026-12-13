import React, { useEffect, useMemo, useState } from "react";
import { api, apiRoot } from "./api";
import { AdminActionButton } from "./AdminActionButton";

const categories = ["All Equipment", "Cardio", "Strength", "Free Weights", "Accessories"];
const fields = [
  ["name", "Equipment name", "text"], ["category", "Category", "select"],
  ["purpose", "Main purpose", "text"], ["muscles_involved", "Muscles involved", "textarea"],
  ["how_it_works", "How it works", "textarea"], ["usage_instructions", "Usage instructions", "textarea"],
  ["safety_precautions", "Safety precautions", "textarea"], ["benefits", "Main benefits", "textarea"],
  ["trainer_guidance", "Trainer guidance", "textarea"], ["image_credit", "Image credit", "text"],
  ["image_source", "Image source URL", "url"], ["image_license", "Image license", "text"],
  ["video_url", "Public YouTube video URL", "url"], ["video_credit", "Video publisher", "text"],
];

function rowsOf(data) { return Array.isArray(data) ? data : data?.results || []; }
function imageUrl(path) {
  if (!path) return "/assets/equipment/equipment-fallback.svg";
  if (/^(https?:)?\/\//i.test(path) || path.startsWith("data:")) return path;
  if (path.startsWith("/assets/")) return path;
  const origin = apiRoot.replace(/\/api\/?$/, "");
  return `${origin}${path.startsWith("/") ? path : `/${path}`}`;
}

export function EquipmentImage({ item, className = "" }) {
  const [loaded, setLoaded] = useState(false);
  const [src, setSrc] = useState(() => imageUrl(item.image_path));
  useEffect(() => { setSrc(imageUrl(item.image_path)); setLoaded(false); }, [item.image_path]);
  return <div className={`equipment-image ${loaded ? "is-loaded" : "is-loading"} ${className}`}>
    {!loaded && <span className="equipment-image-loading" aria-label="Loading equipment image" />}
    <img src={src} alt={`${item.name} in a gym`} loading="lazy" onLoad={() => setLoaded(true)} onError={() => { if (!src.endsWith("equipment-fallback.svg")) setSrc("/assets/equipment/equipment-fallback.svg"); else setLoaded(true); }} />
  </div>;
}

function EquipmentCredit({ item, tabIndex = 0 }) {
  const requiredSite = item.image_credit?.includes("KeepActive") ? ["KeepActive Australia", "https://keepactive.com.au"] : item.image_credit?.includes("LocalFitness") ? ["LocalFitness Australia", "https://www.localfitness.com.au"] : null;
  return <small className="equipment-credit">Photo: {item.image_credit || "Source credited"}{requiredSite && <> | <a href={requiredSite[1]} target="_blank" rel="noreferrer" tabIndex={tabIndex}>{requiredSite[0]}</a></>}{item.image_source && <> | <a href={item.image_source} target="_blank" rel="noreferrer" tabIndex={tabIndex}>Source &amp; license</a></>}{item.image_license && <> | {item.image_license}</>}</small>;
}

function EquipmentCard({ item, index, onOpen }) {
  const [expanded, setExpanded] = useState(false);
  const details = [
    ["How it works", item.how_it_works],
    ["Basic use", item.usage_instructions],
    ["Safety instructions", item.safety_precautions],
    ["Benefits", item.benefits],
    ["Muscles involved", item.muscles_involved],
    ["Trainer guidance", item.trainer_guidance],
  ].filter(([, text]) => text);
  const detailsId = `equipment-details-${item.slug}`;

  return <article className={`equipment-card ${expanded ? "is-expanded" : ""}`} style={{ "--equipment-delay": `${(index % 6) * 45}ms` }}>
    <a className="equipment-card-image-link" href={`/equipment/${item.slug}`} onClick={onOpen} aria-label={`View full guide for ${item.name}`}><EquipmentImage item={item} /></a>
    <div className="equipment-card-copy">
      <a className="equipment-card-title" href={`/equipment/${item.slug}`} onClick={onOpen}><h2>{item.name}</h2></a>
      <p>{item.purpose}</p>
      <div className="equipment-card-muscles"><b>Muscles involved</b><span>{item.muscles_involved}</span></div>
      <div className={`equipment-expand ${expanded ? "is-open" : ""}`} id={detailsId} aria-hidden={!expanded}>
        <div className="equipment-expand-inner">
          <span className="equipment-category equipment-expanded-category">{item.category}</span>
          <div className="equipment-expanded-details">
            {details.map(([title, text]) => <section key={title}><h3>{title}</h3><p>{text}</p></section>)}
          </div>
          {item.video_url && <a className="equipment-video-link" href={item.video_url} target="_blank" rel="noreferrer" tabIndex={expanded ? 0 : -1}>Watch the equipment tutorial <svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9" /></svg>{item.video_credit && <small>{item.video_credit}</small>}</a>}
          <EquipmentCredit item={item} tabIndex={expanded ? 0 : -1} />
          <a className="equipment-full-guide" href={`/equipment/${item.slug}`} onClick={onOpen} tabIndex={expanded ? 0 : -1}>Open full guide <svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6" /></svg></a>
        </div>
      </div>
      <button className="equipment-read-toggle" type="button" aria-expanded={expanded} aria-controls={detailsId} onClick={() => setExpanded(value => !value)}>
        {expanded ? "Read Less" : "Read More"}<span className={expanded ? "equipment-read-arrow is-open" : "equipment-read-arrow"} aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6" /></svg></span>
      </button>
    </div>
  </article>;
}

export function EquipmentPage({ navigate, slug = "" }) {
  const [items, setItems] = useState([]); const [busy, setBusy] = useState(true); const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [category, setCategory] = useState("All Equipment"); const [query, setQuery] = useState("");
  useEffect(() => { let active = true; setBusy(true); setError(""); api("/equipment-catalog/").then(data => { if (active) setItems(rowsOf(data)); }).catch(err => { if (active) setError(err.message); }).finally(() => { if (active) setBusy(false); }); return () => { active = false; }; }, [reloadKey]);
  const current = items.find(item => item.slug === slug);
  const filtered = useMemo(() => items.filter(item => (category === "All Equipment" || item.category === category) && `${item.name} ${item.category} ${item.purpose} ${item.muscles_involved}`.toLowerCase().includes(query.toLowerCase())), [items, category, query]);
  const go = (path, event) => { if (event && (event.metaKey || event.ctrlKey || event.button !== 0)) return; event?.preventDefault(); navigate(path); };
  if (slug) return <main className="equipment-detail-page"><button className="equipment-back" onClick={() => navigate("/equipment")}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg> Back to Equipment</button>{busy && !current ? <div className="equipment-loading-state" role="status">Loading equipment details...</div>  : error && !current ? <section className="equipment-empty" role="alert"><h1>Could not load this guide</h1><p>{error}</p><button className="button button-primary" onClick={() => setReloadKey(value => value + 1)}>Try again</button></section> : !current ? <section className="equipment-empty"><h1>Equipment not found</h1><p>This guide may have been removed or renamed.</p><button className="button button-primary" onClick={() => navigate("/equipment")}>Back to Equipment</button></section> : <article className="equipment-detail-card">
    <EquipmentImage item={current} className="equipment-detail-photo" /><div className="equipment-detail-copy"><span className="equipment-category">{current.category}</span><h1>{current.name}</h1><p className="equipment-purpose">{current.purpose}</p><EquipmentCredit item={current} />
      <div className="equipment-detail-grid">{[["How it works", current.how_it_works], ["How to use it", current.usage_instructions], ["Safety first", current.safety_precautions], ["Main benefits", current.benefits], ["Muscles involved", current.muscles_involved], ["Trainer guidance", current.trainer_guidance]].map(([title, text]) => <section key={title}><h2>{title}</h2><p>{text}</p></section>)}</div>
      <p className="equipment-beginner-note">New to this equipment? Ask a trainer to check the setup and demonstrate the movement before you begin.</p>
    </div></article>}</main>;
  return <main className="inner-page equipment-page"><section className="inner-hero equipment-hero"><span className="section-kicker">THE FITCORE FLOOR</span><h1>Get to know<br /><em>your equipment.</em></h1><p>Simple, beginner-friendly guides to the machines and weights you will find in the gym. Learn the setup, the muscles involved, and what to keep in mind for a safer workout.</p></section>
    <section className="equipment-browser"><div className="equipment-toolbar"><label className="equipment-search"><span className="equipment-search-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7.5" /><path d="m16.5 16.5 4 4" /></svg></span><input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Search equipment" aria-label="Search equipment" /></label><div className="equipment-filters" aria-label="Filter equipment category">{categories.map(value => <button key={value} className={category === value ? "active" : ""} onClick={() => setCategory(value)}>{value}</button>)}</div></div>
      {busy ? <div className="equipment-grid" role="status" aria-label="Loading equipment">{Array.from({ length: 6 }, (_, index) => <div className="equipment-skeleton" key={index}><i /><span /><span /></div>)}</div> : error ? <div className="equipment-empty equipment-error" role="alert"><h2>Could not load the equipment guide</h2><p>{error}</p><button className="button button-primary" onClick={() => setReloadKey(value => value + 1)}>Try again</button></div> : filtered.length ? <div className="equipment-grid">{filtered.map((item, index) => <EquipmentCard key={item.slug} item={item} index={index} onOpen={event => go(`/equipment/${item.slug}`, event)} />)}</div> : <div className="equipment-empty"><h2>{items.length ? "No matching equipment" : "No equipment guides yet"}</h2><p>{items.length ? "Try another search or select all equipment." : "Equipment guides will appear here once they have been added."}</p>{items.length > 0 && <button onClick={() => { setCategory("All Equipment"); setQuery(""); }}>View all equipment</button>}</div>}
    </section>
  </main>;
}

export function EquipmentManager({ headerContent }) {
  const [items, setItems] = useState([]); const [busy, setBusy] = useState(true); const [error, setError] = useState("");
  const [notice, setNotice] = useState(""); const [editing, setEditing] = useState(null); const [saving, setSaving] = useState(false);
  async function load() { setBusy(true); setError(""); try { setItems(rowsOf(await api("/equipment-catalog/"))); } catch (err) { setError(err.message); } finally { setBusy(false); } }
  useEffect(() => { load(); }, []);
  function startEdit(item = {}) { setEditing(item); setError(""); setNotice(""); }
  async function submit(event) {
    event.preventDefault(); if (saving) return; setSaving(true); setError("");
    const form = new FormData(event.currentTarget); if (!form.get("image")?.size) form.delete("image");
    try { await api(`/equipment-catalog/${editing.slug ? `${editing.slug}/` : ""}`, { method: editing.slug ? "PATCH" : "POST", body: form }); setEditing(null); setNotice(editing.slug ? "Equipment guide updated." : "Equipment added to the guide."); await load(); }
    catch (err) { setError(err.message); } finally { setSaving(false); }
  }
  async function remove(item) { if (!window.confirm(`Delete ${item.name} from the equipment guide?`)) return; try { await api(`/equipment-catalog/${item.slug}/`, { method: "DELETE" }); setNotice(`${item.name} deleted.`); await load(); } catch (err) { setError(err.message); } }
  return <div className="admin-content equipment-manager">{headerContent}<div className="resource-heading"><div><span className="section-kicker">PUBLIC EQUIPMENT GUIDE</span><h2>Equipment Management</h2><p>Add and maintain equipment guides, photos, safety instructions, and tutorial videos.</p></div><button className="button button-primary" onClick={() => startEdit()}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg> Add equipment</button></div>
    {notice && <div className="notice-bar">{notice}<button onClick={() => setNotice("")}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m18 6-12 12M6 6l12 12" /></svg></button></div>}{error && <p className="form-error" role="alert">{error}</p>}
    <section className="panel data-panel"><div className="table-toolbar"><span>{busy ? "Loading..." : `${items.length} guides`}</span><button className="text-button" onClick={load}>Refresh <svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.5 9a7 7 0 0 1 12-2L20 12M4 12l2.5 5a7 7 0 0 0 12-2" /></svg></button></div><div className="equipment-admin-list">{busy ? <div className="empty-state">Loading equipment...</div> : items.map(item => <article className="equipment-admin-row" key={item.slug}><EquipmentImage item={item} /><div><span className="equipment-category">{item.category}</span><h3>{item.name}</h3><p>{item.purpose}</p></div><div className="row-actions"><AdminActionButton action="edit" label={`Edit ${item.name}`} onClick={() => startEdit(item)} /><AdminActionButton action="delete" label={`Delete ${item.name}`} onClick={() => remove(item)} /></div></article>)}</div></section>
    {editing && <div className="overlay" onMouseDown={event => { if (event.target === event.currentTarget) setEditing(null); }}><form className="edit-dialog equipment-edit-dialog" onSubmit={submit} encType="multipart/form-data"><div className="dialog-title"><div><span className="section-kicker">EQUIPMENT GUIDE</span><h3>{editing.slug ? `Edit ${editing.name}` : "Add equipment"}</h3></div><button type="button" aria-label="Close" onClick={() => setEditing(null)}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m18 6-12 12M6 6l12 12" /></svg></button></div><div className="edit-grid">{fields.map(([key, label, type]) => <label key={key} className={type === "textarea" ? "equipment-wide-field" : ""}>{label}{type === "textarea" ? <textarea name={key} defaultValue={editing[key] || ""} rows={3} required /> : type === "select" ? <select name={key} defaultValue={editing.category || "Cardio"}>{categories.slice(1).map(value => <option key={value}>{value}</option>)}</select> : <input type={type} name={key} defaultValue={editing[key] || ""} required={key === "name"} />}</label>)}<label className="equipment-wide-field">Equipment image<input type="file" name="image" accept="image/jpeg,image/png,image/webp" /><small>JPEG, PNG, or WebP; maximum 8 MB. Leave empty to keep the current image.</small>{editing.image_path && <span>Current image: {editing.image_path.split("/").pop()}</span>}</label></div>{error && <p className="form-error">{error}</p>}<div className="dialog-actions"><button type="button" className="button button-outline" onClick={() => setEditing(null)}>Cancel</button><button className="button button-primary" disabled={saving}>{saving ? "Saving..." : "Save equipment"}</button></div></form></div>}
  </div>;
}

const inventoryConditions = ["Excellent", "Good", "Needs Maintenance", "Under Maintenance", "Out of Service"];

export function EquipmentInventoryManager({ headerContent }) {
  const [items, setItems] = useState([]); const [busy, setBusy] = useState(true); const [error, setError] = useState("");
  const [notice, setNotice] = useState(""); const [editing, setEditing] = useState(null); const [saving, setSaving] = useState(false);
  async function load() { setBusy(true); setError(""); try { setItems(rowsOf(await api("/equipment/"))); } catch (err) { setError(err.message); } finally { setBusy(false); } }
  useEffect(() => { load(); }, []);
  function startEdit(item = {}) { setEditing(item); setError(""); setNotice(""); }
  async function submit(event) {
    event.preventDefault(); if (saving) return; setSaving(true); setError("");
    const form = new FormData(event.currentTarget); if (!form.get("image")?.size) form.delete("image");
    for (const key of ["purchase_date", "last_maintenance_date", "next_maintenance_date"]) if (!form.get(key)) form.delete(key);
    try { await api(`/equipment/${editing.equipment_id ? `${editing.equipment_id}/` : ""}`, { method: editing.equipment_id ? "PUT" : "POST", body: form }); setEditing(null); setNotice(editing.equipment_id ? "Equipment record updated." : "Equipment added."); await load(); }
    catch (err) { setError(err.message); } finally { setSaving(false); }
  }
  async function remove(item) { if (!window.confirm(`Delete ${item.equipment_name} from the equipment inventory?`)) return; try { await api(`/equipment/${item.equipment_id}/`, { method: "DELETE" }); setNotice("Equipment deleted."); await load(); } catch (err) { setError(err.message); } }
  return <div className="admin-content equipment-manager">{headerContent}<div className="resource-heading"><div><span className="section-kicker">GYM FLOOR INVENTORY</span><h2>Equipment</h2><p>Track condition, availability, and planned maintenance dates.</p></div><button className="button button-primary" onClick={() => startEdit()}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg> Add equipment</button></div>
    {notice && <div className="notice-bar">{notice}<button onClick={() => setNotice("")}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m18 6-12 12M6 6l12 12" /></svg></button></div>}{error && <p className="form-error" role="alert">{error}</p>}
    <section className="panel data-panel"><div className="table-toolbar"><span>{busy ? "Loading..." : `${items.length} inventory records`}</span><button className="text-button" onClick={load}>Refresh <svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.5 9a7 7 0 0 1 12-2L20 12M4 12l2.5 5a7 7 0 0 0 12-2" /></svg></button></div><div className="equipment-admin-list">{busy ? <div className="empty-state">Loading equipment...</div> : items.length ? items.map(item => <article className="equipment-admin-row" key={item.equipment_id}><EquipmentImage item={{ name: item.equipment_name, image_path: item.image_path || item.catalog_guide?.image_path }} /><div><span className={`equipment-condition ${item.is_maintenance_due ? "condition-warning" : ""}`}>{item.condition_status}{item.is_maintenance_due ? " - Attention" : ""}</span><h3>{item.equipment_name} <small>#{item.equipment_id}</small></h3><p>{item.category || "Uncategorized"} | Next maintenance: {item.next_maintenance_date || "Not scheduled"}{item.notes ? ` | ${item.notes}` : ""}</p></div><div className="row-actions"><AdminActionButton action="edit" label={`Edit ${item.equipment_name}`} onClick={() => startEdit(item)} /><AdminActionButton action="delete" label={`Delete ${item.equipment_name}`} onClick={() => remove(item)} /></div></article>) : <div className="empty-state">No inventory records have been added yet.</div>}</div></section>
    {editing && <div className="overlay" onMouseDown={event => { if (event.target === event.currentTarget) setEditing(null); }}><form className="edit-dialog equipment-edit-dialog" onSubmit={submit} encType="multipart/form-data"><div className="dialog-title"><div><span className="section-kicker">PHYSICAL EQUIPMENT</span><h3>{editing.equipment_id ? `Edit ${editing.equipment_name}` : "Add equipment"}</h3></div><button type="button" aria-label="Close" onClick={() => setEditing(null)}><svg className="equipment-inline-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m18 6-12 12M6 6l12 12" /></svg></button></div><div className="edit-grid">
      <label>Equipment name<input name="equipment_name" defaultValue={editing.equipment_name || ""} required maxLength={100} /></label><label>Category<input name="category" defaultValue={editing.category || ""} placeholder="Cardio, Strength, Free Weights" /></label>
      <label>Purchase date<input type="date" name="purchase_date" defaultValue={editing.purchase_date || ""} /></label><label>Last maintenance date<input type="date" name="last_maintenance_date" defaultValue={editing.last_maintenance_date || ""} /></label><label>Next maintenance date<input type="date" name="next_maintenance_date" defaultValue={editing.next_maintenance_date || ""} /></label>
      <label>Current condition<select name="condition_status" defaultValue={editing.condition_status || "Good"}>{inventoryConditions.map(value => <option key={value}>{value}</option>)}</select></label>
      <label className="equipment-wide-field">Maintenance notes<textarea name="notes" defaultValue={editing.notes || ""} rows={3} /></label><label className="equipment-wide-field">Equipment image<input type="file" name="image" accept="image/jpeg,image/png,image/webp" /><small>JPEG, PNG, or WebP; maximum 8 MB. A matching equipment guide photo is used when no inventory photo is uploaded.</small></label>
    </div>{error && <p className="form-error">{error}</p>}<div className="dialog-actions"><button type="button" className="button button-outline" onClick={() => setEditing(null)}>Cancel</button><button className="button button-primary" disabled={saving}>{saving ? "Saving..." : "Save equipment"}</button></div></form></div>}
  </div>;
}
