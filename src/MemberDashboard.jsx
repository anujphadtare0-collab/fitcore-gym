import React, { useCallback, useEffect, useMemo, useState } from "react";
import { api, apiRoot, getTokens, logout } from "./api";
import { EquipmentImage } from "./Equipment";

const TABS = [["overview", "Overview"], ["attendance", "My Attendance"], ["equipment", "My Equipment"], ["diets", "My Diet Plan"], ["workouts", "My Workout Plan"], ["trainer", "My Trainer"], ["payments", "Payments"], ["notifications", "Notifications"], ["profile", "My Profile"]];
const WELLNESS_FIELDS = [
  ["age", "Age", "number"],
  ["height_cm", "Height (cm)", "number"],
  ["body_weight_kg", "Weight (kg)", "number"],
  ["fitness_experience", "Fitness experience", "text"],
  ["fitness_goals", "Fitness goals", "textarea"],
  ["exercise_limitations", "Exercise limitations", "textarea"],
  ["food_preferences", "Food preferences", "textarea"],
  ["food_allergies", "Food allergies", "textarea"],
  ["dietary_restrictions", "Dietary restrictions", "textarea"],
];
const asRows = data => Array.isArray(data) ? data : data?.results || [];
function todayString() { const date = new Date(); return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2, "0") + "-" + String(date.getDate()).padStart(2, "0"); }
function timeLabel(value) { return value ? value.slice(0, 5) : "Not recorded"; }
function durationLabel(minutes) { return minutes == null ? "In progress" : Math.floor(minutes / 60) + "h " + (minutes % 60) + "m"; }
function youtubeEmbedUrl(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== "https:") return "";
    const host = url.hostname.toLowerCase();
    const videoId = host === "youtu.be"
      ? url.pathname.split("/").filter(Boolean)[0]
      : host === "youtube.com" || host === "www.youtube.com" || host === "m.youtube.com"
        ? url.pathname === "/watch" ? url.searchParams.get("v") : url.pathname.match(/^\/(?:embed|shorts)\/([^/]+)/)?.[1]
        : "";
    return /^[A-Za-z0-9_-]{11}$/.test(videoId || "")
      ? `https://www.youtube-nocookie.com/embed/${videoId}?rel=0`
      : "";
  } catch {
    return "";
  }
}
const MEAL_FIELDS = [["Breakfast", "breakfast"], ["Morning snack", "morning_snack"], ["Lunch", "lunch"], ["Evening snack", "evening_snack"], ["Dinner", "dinner"]];
const TAB_ICONS = {
  overview: "M3 3h7v7H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 14h7v7H3z",
  attendance: "M4 5h16v16H4zM8 3v4m8-4v4M4 10h16m-12 4h2m3 0h2m-7 4h2",
  equipment: "M6 8v8m12-8v8M3 10v4m18-4v4M6 12h12M8 9h8v6H8z",
  diets: "M20 4c-8 0-14 3-14 10a6 6 0 0 0 6 6c7 0 10-6 8-16ZM4 20c3-5 6-8 11-11",
  workouts: "M6 8v8m12-8v8M3 10v4m18-4v4M6 12h12",
  trainer: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 9a8 8 0 0 1 16 0",
  payments: "M3 5h18v14H3zM3 10h18m-14 5h4",
  notifications: "M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4",
  profile: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 9a8 8 0 0 1 16 0",
};

function EquipmentVideo({ item, guide }) {
  const [open, setOpen] = useState(false);
  const embedUrl = youtubeEmbedUrl(guide.video_url);
  if (!embedUrl) return null;
  return <details className="member-equipment-video" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>Watch how to use it</summary>
    {open && <div className="member-equipment-video-player"><iframe src={embedUrl} title={`${item.equipment_name} usage video`} loading="lazy" referrerPolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowFullScreen /><small>{guide.video_credit ? `Video: ${guide.video_credit}` : "Video demonstration"} · <a href={guide.video_url} target="_blank" rel="noreferrer">Open on YouTube</a></small></div>}
  </details>;
}

const NUTRITION_ICON_PATHS = {
  calories: <><path d="M12 22a7 7 0 0 0 7-7c0-4-3-6-4-10-2 2-2 4-2 4s-2-2-2-5c-4 4-6 7-6 11a7 7 0 0 0 7 7Z" /><path d="M10 17a2 2 0 1 0 4 0c0-1-1-2-2-3-1 1-2 2-2 3Z" /></>,
  protein: <><path d="M6.5 6.5v11m11-11v11M3 10v4m18-4v4M6.5 12h11" /></>,
  carbohydrates: <><path d="M12 22V8" /><path d="M12 12c-4 0-6-2-6-5 4 0 6 2 6 5Zm0-3c0-4 2-6 6-6 0 4-2 6-6 6Zm0 8c-4 0-6-2-6-5 4 0 6 2 6 5Zm0-3c0-4 2-6 6-6 0 4-2 6-6 6Z" /></>,
  fat: <><path d="M12 22a7 7 0 0 0 7-7c0-4-7-12-7-12S5 11 5 15a7 7 0 0 0 7 7Z" /><path d="M9 16a3 3 0 0 0 3 3" /></>,
  fiber: <><path d="M20.5 3.5C12 3 5 5 4 12c-.5 4 2 7 6 7 7 0 10-7 10.5-15.5Z" /><path d="M3 21c3-5 7-9 13-13" /></>,
};

function NutritionIcon({ type }) {
  return <svg className="diet-nutrition-icon" viewBox="0 0 24 24" aria-hidden="true">{NUTRITION_ICON_PATHS[type]}</svg>;
}

function NutritionSparkle() {
  return <svg className="diet-nutrition-sparkle" viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z" /><path d="m19 16 .9 2.1L22 19l-2.1.9L19 22l-.9-2.1L16 19l2.1-.9L19 16Z" /></svg>;
}

function DietArrow({ direction }) {
  const isPrevious = direction === "previous";
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d={isPrevious ? "m15 18-6-6 6-6" : "m9 18 6-6-6-6"} /></svg>;
}

const EQUIPMENT_PHOTOS = [
  [/treadmill/i, "/assets/equipment/treadmill.jpg"],
  [/dumbbell/i, "/assets/equipment/dumbbells.jpg"],
  [/exercise bike|stationary bike|cycle/i, "/assets/equipment/exercise-bike.jpg"],
  [/bench press|chest press/i, "/assets/equipment/chest-press.jpg"],
  [/\bleg press\b/i, "/assets/equipment/leg-press.jpg"],
  [/cable/i, "/assets/equipment/cable-crossover.jpg"],
  [/rowing|rower/i, "/assets/equipment/rowing-machine.jpg"],
];

function equipmentPhotoPath(item) {
  const name = item.equipment_name || item.catalog_guide?.name || "";
  return item.image_path || item.catalog_guide?.image_path
    || EQUIPMENT_PHOTOS.find(([pattern]) => pattern.test(name))?.[1]
    || "/assets/equipment/equipment-fallback.svg";
}

function EquipmentCarousel({ equipment }) {
  const [activeIndex, setActiveIndex] = useState(0);
  useEffect(() => setActiveIndex(index => equipment.length ? index % equipment.length : 0), [equipment.length]);
  useEffect(() => {
    if (equipment.length < 2 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return undefined;
    const timer = window.setInterval(() => setActiveIndex(index => (index + 1) % equipment.length), 3000);
    return () => window.clearInterval(timer);
  }, [equipment.length]);

  if (!equipment.length) return null;
  const active = equipment[activeIndex] || equipment[0];
  const guide = active.catalog_guide;
  const offsets = equipment.length === 1 ? [0] : [-1, 0, 1];
  const pick = index => (index + equipment.length) % equipment.length;
  const previous = () => setActiveIndex(index => pick(index - 1));
  const next = () => setActiveIndex(index => pick(index + 1));

  return <div className="member-equipment-experience">
    <div className="member-equipment-carousel" aria-label="Gym equipment carousel">
      <div className="member-equipment-stage" role="group" aria-label={`${activeIndex + 1} of ${equipment.length}: ${active.equipment_name}`}>
        {offsets.map(offset => {
          const index = pick(activeIndex + offset);
          const item = equipment[index];
          const position = offset < 0 ? "previous" : offset > 0 ? "next" : "active";
          return <button
            type="button"
            key={`${item.equipment_id}-${offset}`}
            className={`member-equipment-slide is-${position}`}
            aria-label={`${position === "active" ? "Selected" : "View"} ${item.equipment_name}`}
            aria-pressed={position === "active"}
            onClick={() => setActiveIndex(index)}
          >
            <EquipmentImage item={{ name: item.equipment_name, image_path: equipmentPhotoPath(item) }} />
            <span className="member-equipment-slide-caption">{item.equipment_name}</span>
          </button>;
        })}
        {equipment.length > 1 && <>
          <button type="button" className="member-equipment-arrow member-equipment-arrow-prev" onClick={previous} aria-label="Previous equipment"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg></button>
          <button type="button" className="member-equipment-arrow member-equipment-arrow-next" onClick={next} aria-label="Next equipment"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg></button>
        </>}
      </div>
      <div className="member-equipment-pagination" role="group" aria-label="Choose equipment">
        {equipment.map((item, index) => <button key={item.equipment_id} type="button" aria-label={item.equipment_name} aria-current={activeIndex === index ? "true" : undefined} className={activeIndex === index ? "active" : ""} onClick={() => setActiveIndex(index)} />)}
      </div>
    </div>

    <article className="member-equipment-detail">
      <header className="member-equipment-detail-heading">
        <div><span className="member-equipment-type">{active.category || guide?.category || "Gym equipment"}</span><h3>{active.equipment_name}</h3></div>
        <div className="member-equipment-statuses">
          <span className={`equipment-condition ${active.is_maintenance_due ? "condition-warning" : active.is_available ? "condition-good" : "condition-offline"}`}>{active.condition_status || "Good"}</span>
          <span className={`member-equipment-availability ${active.is_available ? "is-available" : "is-unavailable"}`}><i />{active.is_available ? "Available for use" : "Unavailable for use"}</span>
        </div>
      </header>
      <p className="member-equipment-purpose">{guide?.purpose || active.notes || "Ask a trainer to check the setup and demonstrate safe use."}</p>
      <div className="member-equipment-maintenance"><span>Last maintenance <b>{active.last_maintenance_date || "Not recorded"}</b></span><span>Next maintenance <b>{active.next_maintenance_date || "Not scheduled"}</b></span></div>
      {guide ? <details className="member-equipment-guide">
        <summary>Usage and safety guide</summary>
        <div className="member-equipment-guide-content">
          {guide.how_it_works && <section><h4>How it works</h4><p>{guide.how_it_works}</p></section>}
          {guide.usage_instructions && <section><h4>How to use it</h4><p>{guide.usage_instructions}</p></section>}
          {guide.safety_precautions && <section><h4>Safety</h4><p>{guide.safety_precautions}</p></section>}
          {guide.benefits && <section><h4>Benefits</h4><p>{guide.benefits}</p></section>}
        </div>
      </details> : <p className="member-equipment-guide-fallback">No written guide is available for this item. Ask a trainer to demonstrate setup and safety before use.</p>}
      {guide?.video_url && <EquipmentVideo item={active} guide={guide} />}
      {!active.is_available && <strong className="equipment-unavailable">Do not use this equipment until it is cleared by gym staff.</strong>}
    </article>
  </div>;
}

const DIET_MEALS = [
  { title: "Lunch", keys: ["lunch"], description: "Roti or rice with dal, a vegetable, and salad; adjust portions to your needs." },
  { title: "Dinner", keys: ["dinner"], description: "Roti with vegetables and dal, or curd if suitable for you." },
  { title: "Evening Snack", keys: ["evening", "eveningsnack", "evening_snack"], description: "A snack chosen for this meal in your plan." },
  { title: "Breakfast", keys: ["breakfast"], description: "Breakfast chosen for this meal in your plan." },
  { title: "Mid-morning Snack", keys: ["midmorning", "midmorningsnack", "morning_snack", "morningsnack"], description: "A snack chosen for this meal in your plan." },
];
const mealKey = value => String(value).toLowerCase().replace(/[^a-z]/g, "");
function resolveDietImage(value) {
  if (/^(https?:)?\/\//i.test(value || "") || value?.startsWith("data:")) return value;
  if (!value || value.startsWith("/assets/")) return value || "/assets/equipment/equipment-fallback.svg";
  const origin = apiRoot.replace(/\/api\/?$/, "");
  return `${origin}${value.startsWith("/") ? value : `/${value}`}`;
}
function MealSchedule({ plan }) {
  const week = plan.meals?.week_1 && typeof plan.meals.week_1 === "object" ? plan.meals.week_1 : null;
  const days = week && Object.keys(week).length ? Object.keys(week) : ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"];
  const [activeDay, setActiveDay] = useState(days.includes("Day 1") ? "Day 1" : days[0]);
  const [activeMeal, setActiveMeal] = useState(0);
  const [paused, setPaused] = useState(false);
  const [nutritionOpen, setNutritionOpen] = useState(false);
  const dragStart = React.useRef(null);
  const tiltRef = React.useRef(null);
  const day = days.includes(activeDay) ? activeDay : days[0];
  const dayMeals = week?.[day] || plan.meals || {};
  const meal = DIET_MEALS[activeMeal];
  const normalized = Object.fromEntries(Object.entries(dayMeals || {}).map(([key, value]) => [mealKey(key), value]));
  const mealValue = meal.keys.map(key => normalized[mealKey(key)]).find(value => value != null);
  const mealInfo = typeof mealValue === "object" ? mealValue : {};
  const title = mealInfo.food_name || meal.title;
  const description = mealInfo.description || (typeof mealValue === "string" ? mealValue : "") || meal.description;
  const photoPath = mealInfo.image_url || mealInfo.image_path || "";
  const imageUrl = photoPath ? resolveDietImage(photoPath) : "";
  const photoCredit = mealInfo.image_credit || (photoPath ? "Gym-provided image" : "Food photo not added yet");
  const photoSource = mealInfo.image_source || "";
  const nutrition = mealInfo.nutrition || {};
  const showMeal = index => { setActiveMeal((index + DIET_MEALS.length) % DIET_MEALS.length); setNutritionOpen(false); };
  useEffect(() => {
    if (paused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return undefined;
    const timer = window.setInterval(() => setActiveMeal(index => (index + 1) % DIET_MEALS.length), 5000);
    return () => window.clearInterval(timer);
  }, [paused, day]);
  function selectDay(value) { setActiveDay(value); setActiveMeal(0); setNutritionOpen(false); }
  function tiltCard(event) {
    if (!tiltRef.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const bounds = tiltRef.current.getBoundingClientRect();
    const x = (event.clientX - bounds.left) / bounds.width;
    const y = (event.clientY - bounds.top) / bounds.height;
    tiltRef.current.style.setProperty("--tilt-x", `${(0.5 - y) * 7}deg`);
    tiltRef.current.style.setProperty("--tilt-y", `${(x - 0.5) * 9}deg`);
  }
  return <div className="diet-experience" onMouseEnter={() => setPaused(true)} onMouseLeave={() => { setPaused(false); if (tiltRef.current) { tiltRef.current.style.setProperty("--tilt-x", "0deg"); tiltRef.current.style.setProperty("--tilt-y", "0deg"); } }} onFocus={() => setPaused(true)} onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setPaused(false); }}>
    <div className="diet-day-nav" role="tablist" aria-label="Select diet plan day">{days.slice(0, 7).map((item, index) => <button type="button" role="tab" aria-selected={day === item} className={day === item ? "active" : ""} key={item} onClick={() => selectDay(item)}><small>DAY</small>{index + 1}</button>)}</div>
    <article className="diet-3d-stage" onPointerMove={tiltCard} onPointerDown={event => { dragStart.current = event.clientX; }} onPointerUp={event => { if (dragStart.current == null) return; const distance = event.clientX - dragStart.current; if (Math.abs(distance) > 45) showMeal(activeMeal + (distance < 0 ? 1 : -1)); dragStart.current = null; }}>
      <div className="diet-3d-card" ref={tiltRef}>
        <div className={`diet-card-image${nutritionOpen ? " nutrition-open" : ""}${imageUrl ? "" : " diet-photo-missing"}`} key={`${mealInfo.meal_id || `${day}-${meal.title}`}-${meal.title}`} onClick={event => { if (!event.target.closest("button")) setNutritionOpen(value => !value); }}>
          {imageUrl && <img className="diet-card-photo" src={imageUrl} alt={`${title} meal`} onError={event => { event.currentTarget.style.display = "none"; event.currentTarget.parentElement?.classList.add("diet-photo-missing"); }} />}
          <div className="diet-food-placeholder" aria-hidden="true"><svg className="diet-food-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8" /><circle cx="12" cy="12" r="4.5" /><path d="M4 3v6m3-6v6M5.5 9v12M18 3v18m0-18c-2 2-3 5-3 8h3" /></svg><span>FITCORE MEAL</span><strong>{title}</strong><small>A matching food photo is unavailable</small></div>
          <span className="diet-card-day">{day} <i>·</i> FITCORE NUTRITION</span>
          <div className="diet-card-caption" key={`${day}-${meal.title}`}><span className="diet-meal-kicker">YOUR DAILY MENU</span><h3>{title}</h3><p>{description}</p></div>
          <button type="button" className="diet-nutrition-trigger" aria-expanded={nutritionOpen} onClick={() => setNutritionOpen(value => !value)}>Nutrition <NutritionSparkle /></button>
          <div className="diet-nutrition-popover" aria-hidden={!nutritionOpen}><b>Nutrition estimate</b><div>{[["Calories", "calories_kcal", "kcal", "calories"], ["Protein", "protein_g", "g", "protein"], ["Carbohydrates", "carbohydrates_g", "g", "carbohydrates"], ["Fat", "fat_g", "g", "fat"], ["Fiber", "fiber_g", "g", "fiber"]].map(([label, key, unit, icon]) => <span key={key}><NutritionIcon type={icon} /><small>{label}</small><strong>{nutrition[key] ?? "—"}<em>{nutrition[key] == null ? "" : unit}</em></strong></span>)}</div><small>Approximate per serving</small></div>
          <button type="button" className="diet-arrow diet-arrow-prev" aria-label="Previous meal" onClick={() => showMeal(activeMeal - 1)}><DietArrow direction="previous" /></button>
          <button type="button" className="diet-arrow diet-arrow-next" aria-label="Next meal" onClick={() => showMeal(activeMeal + 1)}><DietArrow direction="next" /></button>
        </div>
        <div className="diet-card-footer"><span><b>{String(activeMeal + 1).padStart(2, "0")}</b> / 05</span><span>{photoSource ? <>Photo by <a href={photoSource} target="_blank" rel="noreferrer">{photoCredit}</a></> : photoCredit}</span></div>
      </div>
    </article>
    <div className="diet-slider-dots" role="tablist" aria-label="Choose meal">{DIET_MEALS.map((item, index) => <button key={item.title} type="button" role="tab" aria-label={item.title} aria-selected={activeMeal === index} className={activeMeal === index ? "active" : ""} onClick={() => showMeal(index)} />)}</div>
  </div>;
}

const EXERCISE_IMAGES = [
  [/(leg press)/i, "/assets/equipment/leg-press.jpg"],
  [/(squat|hack squat)/i, "/assets/equipment/smith-machine.webp"],
  [/(lunge|split squat)/i, "/assets/equipment/cable-crossover.jpg"],
  [/(calf raise)/i, "/assets/equipment/leg-extension.jpg"],
  [/(triceps pushdown|pushdown|cable fly)/i, "/assets/equipment/cable-crossover.jpg"],
  [/(lat pulldown|pulldown)/i, "/assets/equipment/lat-pulldown.jpg"],
  [/(row|rowing)/i, "/assets/equipment/rowing-machine.jpg"],
  [/(bicep|curl)/i, "/assets/equipment/dumbbells.jpg"],
  [/(chest press|bench press|push.?up)/i, "/assets/equipment/chest-press.jpg"],
  [/(shoulder press|overhead press)/i, "/assets/equipment/shoulder-press.jpg"],
  [/(lateral raise|front raise)/i, "/assets/equipment/shoulder-press.jpg"],
  [/(deadlift|barbell)/i, "/assets/equipment/barbell.jpg"],
  [/(treadmill|run|jog)/i, "/assets/equipment/treadmill.jpg"],
  [/(bike|cycling)/i, "/assets/equipment/exercise-bike.jpg"],
  [/(elliptical)/i, "/assets/equipment/elliptical-trainer.jpg"],
  [/(pec deck|fly)/i, "/assets/equipment/pec-deck.jpg"],
];
const MUSCLE_GROUPS = [
  [/(leg press|squat|lunge)/i, "Quadriceps, glutes and core"],
  [/(calf raise)/i, "Calves"],
  [/(lat pulldown|pulldown)/i, "Lats and biceps"],
  [/(row|rowing)/i, "Back and biceps"],
  [/(bicep|curl)/i, "Biceps"],
  [/(chest press|bench press|push.?up|fly)/i, "Chest, triceps and shoulders"],
  [/(shoulder press|overhead press|lateral raise|front raise)/i, "Shoulders and triceps"],
  [/(deadlift)/i, "Hamstrings, glutes and back"],
  [/(plank|crunch|sit.?up|core)/i, "Core"],
];
function exerciseImage(exercise) {
  const name = typeof exercise === "string" ? exercise : exercise.name || exercise.exercise || "";
  const equipment = typeof exercise === "object" ? exercise.equipment || "" : "";
  return EXERCISE_IMAGES.find(([pattern]) => pattern.test(name))?.[1]
    || (/dumbbell/i.test(equipment) ? "/assets/equipment/dumbbells.jpg" : "")
    || (/cable/i.test(equipment) ? "/assets/equipment/cable-crossover.jpg" : "")
    || (/barbell/i.test(equipment) ? "/assets/equipment/barbell.jpg" : "")
    || EXERCISE_IMAGES.find(([pattern]) => pattern.test(equipment))?.[1]
    || "/assets/equipment/equipment-fallback.svg";
}
function exerciseMuscles(exercise) {
  if (typeof exercise !== "object") return MUSCLE_GROUPS.find(([pattern]) => pattern.test(exercise))?.[1] || "Target muscles not specified";
  const supplied = exercise.target_muscles || exercise.muscle_group || exercise.muscles || exercise.target;
  return supplied || MUSCLE_GROUPS.find(([pattern]) => pattern.test(exercise.name || exercise.exercise || ""))?.[1] || "Target muscles not specified";
}

function WorkoutSchedule({ plan, completedExercises, onToggleComplete }) {
  const schedule = plan.weekly_schedule || {};
  const entries = Object.entries(schedule);
  const days = entries.some(([day]) => /^Day \d+/.test(day))
    ? entries
    : ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map(day => [day, schedule[day] || []]);
  const [activeDay, setActiveDay] = useState(days[0]?.[0]);
  const selected = days.find(([day]) => day === activeDay) || days[0];
  const exercises = Array.isArray(selected?.[1]) ? selected[1] : [];
  const doneCount = exercises.filter((_, index) => completedExercises.has(`${plan.workout_plan_id}-${selected?.[0]}-${index}`)).length;
  const completion = exercises.length ? Math.round(doneCount / exercises.length * 100) : 0;
  return <div className="workout-schedule">
    <div className="workout-day-picker" role="tablist" aria-label={`${plan.title} workout days`}>{days.map(([day, values]) => { const count = Array.isArray(values) ? values.length : 0; const done = Array.from({ length: count }, (_, index) => completedExercises.has(`${plan.workout_plan_id}-${day}-${index}`)).filter(Boolean).length; return <button key={day} role="tab" aria-selected={selected?.[0] === day} className={selected?.[0] === day ? "active" : ""} onClick={() => setActiveDay(day)}><span>{day}</span><small>{count ? `${done}/${count} complete` : "Rest day"}</small></button>; })}</div>
    <section className="workout-day-panel" key={`${plan.workout_plan_id}-${selected?.[0]}`} role="tabpanel"><header className="workout-day-heading"><div><span className="section-kicker">{selected?.[0]}</span><h4>{selected?.[1]?.focus || selected?.[1]?.muscle_group || selected?.[0]?.replace(/^Day\s+\d+\s*[-:]\s*/i, "") || "Assigned session"}</h4></div>{exercises.length > 0 && <div className="workout-progress"><div><small>Session completion</small><b>{completion}%</b></div><span><i style={{ width: `${completion}%` }} /></span></div>}</header>
      {exercises.length ? <div className="workout-exercise-grid">{exercises.map((rawExercise, index) => { const exercise = typeof rawExercise === "string" ? { name: rawExercise } : rawExercise || {}; const name = exercise.name || exercise.exercise || "Exercise"; const key = `${plan.workout_plan_id}-${selected[0]}-${index}`; const isComplete = completedExercises.has(key); const image = exerciseImage(exercise); const reps = exercise.reps_or_duration || exercise.reps || exercise.duration || "Not specified"; const rest = exercise.rest || exercise.rest_duration || (exercise.rest_seconds ? `${exercise.rest_seconds} sec` : "Not specified"); return <article className={`workout-exercise-card${isComplete ? " is-complete" : ""}`} key={key} style={{ "--exercise-order": index }}><div className="workout-exercise-image"><img src={image} alt={`${name} exercise`} loading="lazy" onError={event => { event.currentTarget.onerror = null; event.currentTarget.src = "/assets/equipment/equipment-fallback.svg"; }} /><span>{String(index + 1).padStart(2, "0")}</span></div><div className="workout-exercise-copy"><div className="workout-exercise-title"><div><small>{exercise.equipment || "Workout exercise"}</small><h5>{name}</h5></div><span className="workout-muscle-tag">{exerciseMuscles(exercise)}</span></div><div className="workout-exercise-metrics"><span><small>SETS</small><b>{exercise.sets ?? "Not specified"}</b></span><span><small>REPS</small><b>{reps}</b></span><span><small>REST</small><b>{rest}</b></span></div>{(exercise.description || exercise.instructions || exercise.trainer_instructions) && <p className="workout-exercise-instructions">{exercise.description || exercise.instructions || exercise.trainer_instructions}</p>}<button className="workout-complete-toggle" type="button" aria-pressed={isComplete} onClick={() => onToggleComplete(key)}><span aria-hidden="true">{isComplete ? "OK" : ""}</span>{isComplete ? "Completed" : "Mark complete"}</button></div></article>; })}</div> : <p className="workout-rest-state">Rest / no exercises assigned for this day.</p>}
    </section><small className="workout-session-note">Exercise check-offs apply only to this dashboard session and are not saved to your account.</small>
  </div>;
}
export function MemberDashboard({ navigate }) {
  const user = getTokens().user;
  const [tab, setTab] = useState("overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [completedExercises, setCompletedExercises] = useState(() => new Set());
  const [profile, setProfile] = useState(null); const [wellness, setWellness] = useState(null);
  const [equipment, setEquipment] = useState([]); const [attendance, setAttendance] = useState([]);
  const [diets, setDiets] = useState([]); const [workouts, setWorkouts] = useState([]); const [payments, setPayments] = useState([]);
  const [progressRecords, setProgressRecords] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [busy, setBusy] = useState(false); const [profileSaving, setProfileSaving] = useState(false); const [error, setError] = useState(""); const [notice, setNotice] = useState("");
  const [unavailable, setUnavailable] = useState([]);
  const load = useCallback(async () => {
    setBusy(true); setError("");
    const urls = ["/member/me/", "/member/profile-details/", "/equipment/", "/member/attendance/", "/member/diet-plans/", "/member/workouts/", "/member/payments/", "/member/progress/", "/member/notifications/"];
    const results = await Promise.allSettled(urls.map(url => api(url)));
    const setters = [setProfile, setWellness, value => setEquipment(asRows(value)), value => setAttendance(asRows(value)), value => setDiets(asRows(value)), value => setWorkouts(asRows(value)), value => setPayments(asRows(value)), value => setProgressRecords(asRows(value)), value => setNotifications(asRows(value))];
    setUnavailable(results.flatMap((result, index) => result.status === "rejected" && index !== 2 ? [index] : []));
    results.forEach((result, index) => { if (result.status === "fulfilled") setters[index](result.value); else if (index !== 2) setError(result.reason.message); });
    setBusy(false);
  }, []);
  useEffect(() => { load(); }, [load]);
  const todayAttendance = useMemo(() => attendance.filter(item => item.visit_date === todayString()).sort((a, b) => b.attendance_id - a.attendance_id), [attendance]);
  const openCheckin = todayAttendance.find(item => item.status === "Checked In" && !item.out_time);
  const dashboardStats = useMemo(() => {
    const month = todayString().slice(0, 7);
    return { totalVisits: attendance.length, monthlyVisits: attendance.filter(item => item.visit_date?.slice(0, 7) === month).length, weight: wellness?.body_weight_kg, assignedWorkouts: workouts.length };
  }, [attendance, wellness?.body_weight_kg, workouts]);
  const statValue = (index, value) => busy ? "Loading" : unavailable.includes(index) ? "Unavailable" : value;
  const memberValue = (key, fallback) => profile?.[key] || (unavailable.includes(0) ? "Unavailable" : fallback);
  const memberInitials = (profile?.full_name || user?.username || "M").split(/\s+/).slice(0, 2).map(part => part[0]).join("").toUpperCase();
  async function attendanceAction(action) {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("/attendance/" + action + "/", { method: "POST", body: JSON.stringify({}) });
      setNotice(action === "check-in" ? "You are checked in. Have a great workout!" : "You are checked out. Visit duration: " + durationLabel(result.total_duration_minutes) + ".");
      await load();
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  async function saveWellnessProfile(event) {
    event.preventDefault();
    setProfileSaving(true); setError(""); setNotice("");
    const payload = Object.fromEntries(WELLNESS_FIELDS.map(([key, , type]) => {
      const value = wellness?.[key] ?? "";
      return [key, type === "number" ? (value === "" ? null : Number(value)) : value];
    }));
    try {
      setWellness(await api("/member/profile-details/", { method: "PATCH", body: JSON.stringify(payload) }));
      setNotice("Your profile details have been saved.");
    } catch (err) {
      setError(err.message);
    } finally {
      setProfileSaving(false);
    }
  }
  async function signOut() { await logout(); navigate("/login/member", true); }
  useEffect(() => {
    if (!sidebarOpen) return undefined;
    const closeOnEscape = event => { if (event.key === "Escape") setSidebarOpen(false); };
    const closeOnOutside = event => { if (!event.target.closest?.(".member-sidebar, .member-menu-toggle")) setSidebarOpen(false); };
    window.addEventListener("keydown", closeOnEscape);
    document.addEventListener("click", closeOnOutside);
    return () => {
      window.removeEventListener("keydown", closeOnEscape);
      document.removeEventListener("click", closeOnOutside);
    };
  }, [sidebarOpen]);
  function selectSection(key) { setTab(key); setSidebarOpen(false); }
  function toggleExercise(key) { setCompletedExercises(current => { const next = new Set(current); if (next.has(key)) next.delete(key); else next.add(key); return next; }); }
  return <div className={`member-app member-dashboard-animated${sidebarOpen ? " member-sidebar-open" : ""}`}>
    <button className="member-sidebar-backdrop" type="button" aria-label="Close navigation menu" tabIndex={sidebarOpen ? 0 : -1} onClick={() => setSidebarOpen(false)} />
    <aside id="member-navigation" className={`member-sidebar${sidebarOpen ? " is-open" : ""}`} aria-label="Member navigation" aria-hidden={!sidebarOpen}>
      <nav className="member-sidebar-nav">{TABS.map(([key, label]) => <button key={key} type="button" aria-label={label} title={label} aria-current={tab === key ? "page" : undefined} className={tab === key ? "active" : ""} onClick={() => selectSection(key)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d={TAB_ICONS[key]} /></svg><span>{label}</span></button>)}</nav>
      <button type="button" className="member-sidebar-logout" aria-label="Log out" title="Log out" onClick={signOut}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 17l5-5-5-5m5 5H3m9-9h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7" /></svg><span>Log out</span></button>
    </aside>
    <div className="member-shell">
    <header className="member-top"><button type="button" className="member-menu-toggle" aria-label={sidebarOpen ? "Close navigation menu" : "Open navigation menu"} aria-expanded={sidebarOpen} aria-controls="member-navigation" onClick={() => setSidebarOpen(open => !open)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg></button><a href="/" className="brand" aria-label="FitCore home" onClick={event => { event.preventDefault(); navigate("/"); }}><span className="brand-mark">f</span><span><b>FITCORE</b><small>MEMBER SPACE</small></span></a><div className="member-header-actions"><span className="member-avatar" aria-label={`Member ${profile?.full_name || user?.username}`}>{memberInitials}</span><span className="member-header-name">Hi, {profile?.full_name || user?.username}</span><button className="member-icon-button" aria-label="Notifications" title="Notifications" onClick={() => selectSection("notifications")}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4" /></svg></button><button className="member-icon-button" aria-label="Profile settings" title="Profile settings" onClick={() => selectSection("profile")}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7Zm0-6v2m0 15v2m10-9h-2M4 12H2m17.07 7.07-1.42-1.42M6.35 6.35 4.93 4.93m14.14 0-1.42 1.42M6.35 17.65l-1.42 1.42" /></svg></button></div></header>
    <main className="member-content">
      <div className="member-welcome"><span className="section-kicker">YOUR MEMBER DASHBOARD</span><h1><span>Welcome back, {profile?.full_name?.split(" ")[0] || user?.username?.split("@")[0] || "there"}.</span><span className="member-welcome-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M6.5 6.5v11m11-11v11M3.5 9v6m17-6v6M6.5 12h11" /></svg></span></h1><p>Your membership, visits, equipment, and plans in one place.</p></div>

      {notice && <p className="form-success" role="status">{notice}</p>}{error && <p className="form-error" role="alert">{error}</p>}
      {tab === "overview" && <section className="member-tab-content member-overview"><div className="member-overview-grid"><article className="member-digital-card"><div className="member-digital-top"><span>FITCORE <small>MEMBERSHIP</small></span><span className="member-card-chip" aria-hidden="true">FIT</span></div><div className="member-card-member"><span className="member-avatar member-card-avatar">{memberInitials}</span><div><small>MEMBER</small><strong>{profile?.full_name || user?.username || "Member"}</strong></div></div><div className="member-card-meta"><div><small>MEMBER ID</small><b>{profile?.member_id ?? (unavailable.includes(0) ? "Unavailable" : "Not available")}</b></div><div><small>PLAN</small><b>{memberValue("membership_type", "Not assigned")}</b></div><div><small>START DATE</small><b>{memberValue("join_date", "Not recorded")}</b></div><div><small>EXPIRY DATE</small><b>{memberValue("membership_end", "Not recorded")}</b></div></div><span className="member-card-status">{memberValue("status", "Status unavailable")}</span></article><section className="member-stats-grid" aria-label="Fitness statistics"><article><span className="member-stat-icon">V</span><small>Total gym visits</small><strong>{statValue(3, dashboardStats.totalVisits)}</strong><span>Recorded visits</span></article><article><span className="member-stat-icon">M</span><small>This month</small><strong>{statValue(3, dashboardStats.monthlyVisits)}</strong><span>Attendance visits</span></article><article><span className="member-stat-icon">W</span><small>Current weight</small><strong>{statValue(1, dashboardStats.weight != null ? `${dashboardStats.weight} kg` : "Not recorded")}</strong><span>From your profile</span></article><article><span className="member-stat-icon">P</span><small>Workout progress</small><strong>Not tracked</strong><span>{dashboardStats.assignedWorkouts} assigned plan{dashboardStats.assignedWorkouts === 1 ? "" : "s"}</span></article></section></div><div className="member-overview-links"><button onClick={() => setTab("attendance")}>My Attendance <span>View visit history &rarr;</span></button><button onClick={() => setTab("equipment")}>My Equipment <span>Explore gym equipment &rarr;</span></button><button onClick={() => setTab("diets")}>My Diet Plan <span>View nutrition guidance &rarr;</span></button><button onClick={() => setTab("workouts")}>My Workout Plan <span>Open training schedule &rarr;</span></button></div></section>}
      {tab === "trainer" && <section className="member-tab-content"><div className="section-heading member-tab-heading"><h2>My Trainer</h2><p>Your assigned coaching support.</p></div><article className="member-info-card"><span className="member-avatar">{wellness?.trainer_name ? wellness.trainer_name.split(/\s+/).slice(0, 2).map(part => part[0]).join("").toUpperCase() : "FC"}</span><div><small>ASSIGNED TRAINER</small><h3>{wellness?.trainer_name || (unavailable.includes(1) ? "Trainer information unavailable" : "No trainer assigned")}</h3><p>{wellness?.trainer_name ? "Your trainer assignment is managed by the gym team." : "Please contact the gym administrator if you would like a trainer assigned."}</p></div></article></section>}
      {tab === "payments" && <section className="member-tab-content"><div className="section-heading member-tab-heading"><h2>Payment History</h2><p>Transactions recorded for your membership.</p></div>{payments.length ? <section className="panel"><div className="table-scroll"><table><thead><tr><th>Date</th><th>Amount</th><th>Method</th><th>Reference</th><th>Status</th></tr></thead><tbody>{payments.map(payment => <tr key={payment.id}><td>{payment.payment_date || "-"}</td><td>{payment.amount != null ? `\u20b9${Number(payment.amount).toLocaleString("en-IN")}` : "-"}</td><td>{payment.method || "-"}</td><td>{payment.reference || "-"}</td><td>{payment.status || "-"}</td></tr>)}</tbody></table></div></section> : <section className="panel empty-state">{unavailable.includes(6) ? "Payment history could not be loaded. Please try again." : "No payment history is available for your account."}</section>}</section>}
      {tab === "notifications" && <section className="member-tab-content"><div className="section-heading member-tab-heading"><h2>Notifications</h2><p>Updates from your gym team, membership and attendance.</p></div>{openCheckin && <article className="member-info-card"><span className="member-notice-icon">!</span><div><small>ATTENDANCE</small><h3>You are checked in</h3><p>Recorded today at {timeLabel(openCheckin.in_time)}. Remember to check out before leaving.</p></div></article>}{notifications.length ? <div className="member-notification-list">{notifications.map(item => <article className="member-info-card" key={item.notification_id}><span className="member-notice-icon">{item.category === "Membership" ? "M" : item.category === "Training" ? "T" : "F"}</span><div><small>{item.category} · {item.published_at ? new Date(item.published_at).toLocaleString() : "Gym update"}</small><h3>{item.title}</h3><p>{item.message}</p></div></article>)}</div> : !openCheckin && <section className="panel empty-state">{unavailable.includes(8) ? "Notifications could not be loaded. Please try again." : "You are all caught up. New gym updates will appear here."}</section>}</section>}
      {tab === "attendance" && <section className="member-tab-content">
        <div className="member-checkin-card"><div><span className="section-kicker">TODAY · {todayString()}</span><h2>{openCheckin ? "You’re checked in" : "Ready for your workout?"}</h2><p>{openCheckin ? "Checked in at " + timeLabel(openCheckin.in_time) + ". Remember to check out before you leave." : "Check in when you arrive. Your visit time is recorded by the gym server."}</p></div><div className="member-checkin-actions">{openCheckin ? <><span>Check-in {timeLabel(openCheckin.in_time)}</span><button className="button button-primary" disabled={busy} onClick={() => attendanceAction("check-out")}>{busy ? "Working…" : "Check Out"}</button></> : <button className="button button-primary" disabled={busy} onClick={() => attendanceAction("check-in")}>{busy ? "Working…" : "Check In"}</button>}</div></div>
        {todayAttendance.length > 0 && <div className="member-today-visit">{todayAttendance.map(item => <article key={item.attendance_id}><span className={"attendance-status " + (item.status === "Checked In" ? "attendance-open" : "")}>{item.status}</span><span>In: {timeLabel(item.in_time)}</span><span>Out: {timeLabel(item.out_time)}</span><b>{durationLabel(item.total_duration_minutes)}</b></article>)}</div>}
        <section className="panel"><div className="panel-heading"><div><h2>Previous attendance</h2><p>Your server-recorded gym visits</p></div></div>{attendance.length ? <div className="table-scroll"><table><thead><tr><th>Date</th><th>Check-in</th><th>Check-out</th><th>Visit duration</th><th>Status</th></tr></thead><tbody>{attendance.map(item => <tr key={item.attendance_id}><td>{item.visit_date}</td><td>{timeLabel(item.in_time)}</td><td>{timeLabel(item.out_time)}</td><td>{durationLabel(item.total_duration_minutes)}</td><td>{item.status}</td></tr>)}</tbody></table></div> : <p className="empty-state">Your attendance history will appear after your first visit.</p>}</section>
      </section>}
      {tab === "equipment" && <section className="member-tab-content member-equipment-tab"><div className="section-heading member-tab-heading"><h2>Gym equipment</h2><p>Explore your gym equipment, check its condition, and review safe-use guidance before training.</p></div>{equipment.length ? <EquipmentCarousel equipment={equipment} /> : <section className="panel member-equipment-empty"><p className="empty-state">{busy ? "Loading gym equipment…" : unavailable.includes(2) ? "Gym equipment could not be loaded. Please refresh your dashboard and try again." : "No physical equipment has been added to the gym inventory yet."}</p><a className="text-link" href="/equipment">Browse the equipment usage guide →</a></section>}</section>}
      {tab === "diets" && <section className="member-tab-content"><div className="section-heading member-tab-heading"><h2>My Diet Plan</h2><p>Nutrition guidance assigned for you.</p></div>{diets.length ? diets.map(assignment => <article className="member-plan-card member-diet-plan-card" key={assignment.assignment_id}><div className="member-plan-header"><div><span className="equipment-category">{assignment.plan.goal || "Nutrition plan"}</span><h3>{assignment.plan.plan_name}</h3><p>{assignment.plan.description}</p></div><span>{assignment.start_date || "Start date not set"}{assignment.end_date ? " ? " + assignment.end_date : ""}</span></div>{assignment.plan.daily_calories != null && <p className="member-calorie-target"><b>Daily calorie target:</b> {Number(assignment.plan.daily_calories).toLocaleString()} kcal <small>Entered by your gym administrator</small></p>}      <MealSchedule plan={assignment.plan} /><p className="member-plan-note"><b>Hydration:</b> {assignment.plan.hydration_guidance || "Follow thirst and a qualified professional’s advice."}</p>{assignment.notes && <p className="member-plan-note"><b>Trainer / nutritionist notes:</b> {assignment.notes}</p>}{assignment.plan.additional_notes && <p className="member-plan-note">{assignment.plan.additional_notes}</p>}<p className="plan-admin-message">Your plan is managed by the Gym Admin. Contact your trainer for any changes.</p></article>) : <div className="panel empty-state">No diet plan is assigned yet. Please contact the Gym Admin.</div>}<p className="nutrition-safety-note">Nutrition information is general guidance. Calorie targets are provided by the gym administrator, not calculated from your profile. Review allergies and dietary restrictions with a qualified nutrition professional. Minors should involve a parent or guardian and an appropriate professional.</p></section>}
      {tab === "workouts" && <section className="member-tab-content"><div className="section-heading member-tab-heading"><h2>My Workout Plan</h2><p>Your trainer’s schedule and instructions.</p></div>{workouts.length ? workouts.map(plan => <article className="member-plan-card" key={plan.workout_plan_id}><div className="member-plan-header"><div><span className="equipment-category">{plan.difficulty_level || "Training plan"} · {plan.duration_days || 28} days</span><h3>{plan.title}</h3><p>{plan.goal} {plan.description}</p></div><span>{plan.trainer_name || "FitCore trainer"}</span></div>      <WorkoutSchedule key={plan.workout_plan_id} plan={plan} completedExercises={completedExercises} onToggleComplete={toggleExercise} />{plan.trainer_instructions && <p className="member-plan-note"><b>Trainer instructions:</b> {plan.trainer_instructions}</p>}{plan.notes && <p className="member-plan-note"><b>Assigned notes:</b> {plan.notes}</p>}<p className="plan-admin-message">Your plan is managed by the Gym Admin. Contact your trainer for any changes.</p></article>) : <div className="panel empty-state">No workout plan is assigned yet. Please contact your trainer.</div>}<p className="nutrition-safety-note">Start at a comfortable level, allow recovery, and ask your trainer to review limitations and exercise technique.</p></section>}
      {tab === "profile" && <section className="member-tab-content"><div className="section-heading member-tab-heading"><h2>My Profile</h2><p>Fill in your details to help the gym team personalize support.</p></div><form className="panel member-profile-form" onSubmit={saveWellnessProfile}><div className="member-profile-form-grid">{WELLNESS_FIELDS.map(([key, label, type]) => <label key={key}>{label}{type === "textarea" ? <textarea name={key} rows={3} value={wellness?.[key] ?? ""} onChange={event => setWellness(current => ({ ...(current || {}), [key]: event.target.value }))} /> : <input name={key} type={type} value={wellness?.[key] ?? ""} min={type === "number" ? (key === "age" ? "5" : "0.1") : undefined} max={key === "age" ? "120" : undefined} step={type === "number" ? (key === "height_cm" ? "0.1" : key === "body_weight_kg" ? "0.01" : "1") : undefined} onChange={event => setWellness(current => ({ ...(current || {}), [key]: event.target.value }))} />}</label>)}</div><section className="member-profile-grid member-profile-readonly"><div><small>Assigned trainer</small><b>{wellness?.trainer_name || (unavailable.includes(1) ? "Unavailable" : "Not assigned")}</b></div><div><small>Membership</small><b>{memberValue("membership_type", "Not assigned")}</b></div></section><div className="member-profile-actions"><p>Share only details you’re comfortable providing. Your profile does not calculate calorie needs.</p><button className="button button-primary" disabled={profileSaving}>{profileSaving ? "Saving…" : "Save profile"}</button></div></form><section className="panel member-progress-history"><div className="panel-heading"><div><h3>Fitness progress</h3><p>Measurements and workout sessions recorded by your gym team.</p></div></div>{progressRecords.length ? <div className="table-scroll"><table><thead><tr><th>Date</th><th>Weight</th><th>Body fat</th><th>Waist</th><th>Sessions completed</th><th>Notes</th></tr></thead><tbody>{progressRecords.map(record => <tr key={record.member_progress_id}><td>{record.recorded_on}</td><td>{record.weight_kg ? `${record.weight_kg} kg` : "?"}</td><td>{record.body_fat_percent == null ? "?" : `${record.body_fat_percent}%`}</td><td>{record.waist_cm ? `${record.waist_cm} cm` : "?"}</td><td>{record.workout_sessions_completed ?? "?"}</td><td>{record.notes || "?"}</td></tr>)}</tbody></table></div> : <p className="empty-state">No fitness progress entries have been recorded yet.</p>}</section><p className="nutrition-safety-note">Height and body weight are background details only. Calorie targets shown under My Diet Plan are entered by the gym administrator and should be reviewed with a qualified nutrition professional.</p></section>}
      <small className="member-photo-credit">Background photo: <a href="https://commons.wikimedia.org/wiki/File:Personal_Training_at_a_Gym_-_Cable_Crossover.JPG" target="_blank" rel="noreferrer">LocalFitness Australia / Wikimedia Commons</a> (CC BY-SA 3.0)</small>
    </main></div></div>;
}
