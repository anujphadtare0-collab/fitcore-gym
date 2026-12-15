import React, { useCallback, useEffect, useRef, useState } from "react";

import { api, apiRoot, clearSession, getTokens, logout, saveSession } from "./api";

import { EquipmentInventoryManager, EquipmentManager, EquipmentPage, EquipmentImage } from "./Equipment";
import { AttendanceManagement } from "./Attendance";
import { MemberDashboard as MemberWorkspace } from "./MemberDashboard";
import { AdminActionButton } from "./AdminActionButton";
import { AdminPagination } from "./AdminPagination";



const navigation = [["Home", "/"], ["About", "/about"], ["Features", "/features"], ["Equipment", "/equipment"], ["Contact", "/contact"], ["Watch demo", "/demo"]];

const resourceDefinitions = {

  members: { title: "Members", endpoint: "/members/", id: "member_id", search: "full_name,email,phone,membership_type,status", fields: [["full_name", "Full name", "text", true], ["email", "Email", "email"], ["phone", "Phone", "text"], ["gender", "Gender", "select", false, ["Male", "Female", "Other"]], ["join_date", "Join date", "date"], ["membership_type", "Membership", "text"], ["membership_end", "Membership expiry", "date"], ["status", "Status", "select", false, ["Active", "Inactive"]]], columns: [["member_id", "ID"], ["full_name", "Member"], ["email", "Email"], ["membership_type", "Membership"], ["membership_end", "Expiry"], ["status", "Status"]] },

  memberProfiles: { title: "Member Profiles & Progress", endpoint: "/member-profiles/", id: "member_id", fields: [["age", "Age", "number"], ["height_cm", "Height (cm)", "number"], ["body_weight_kg", "Weight (kg)", "number"], ["food_preferences", "Food preferences", "textarea"], ["food_allergies", "Food allergies", "textarea"], ["dietary_restrictions", "Dietary restrictions", "textarea"], ["fitness_experience", "Fitness experience", "text"], ["fitness_goals", "Fitness goals", "textarea"], ["exercise_limitations", "Exercise limitations", "textarea"], ["trainer_id", "Assigned trainer ID", "number"]], columns: [["member_id", "ID"], ["full_name", "Member"], ["body_weight_kg", "Weight (kg)"], ["height_cm", "Height (cm)"], ["trainer_name", "Trainer"], ["fitness_goals", "Goals"]] },

  memberProgress: { title: "Fitness Progress Records", endpoint: "/member-progress/", id: "member_progress_id", fields: [["member_id", "Member ID", "number", true], ["recorded_on", "Record date", "date", true], ["weight_kg", "Weight (kg)", "number"], ["body_fat_percent", "Body fat (%)", "number"], ["chest_cm", "Chest (cm)", "number"], ["waist_cm", "Waist (cm)", "number"], ["hips_cm", "Hips (cm)", "number"], ["workout_sessions_completed", "Workout sessions completed", "number"], ["notes", "Progress notes", "textarea"]], columns: [["member_progress_id", "ID"], ["member_name", "Member"], ["recorded_on", "Date"], ["weight_kg", "Weight (kg)"], ["body_fat_percent", "Body fat (%)"], ["waist_cm", "Waist (cm)"], ["workout_sessions_completed", "Sessions"]] },

  gymNotifications: { title: "Member Notifications", endpoint: "/gym-notifications/", id: "notification_id", fields: [["member_id", "Member ID (blank sends to all members)", "number"], ["title", "Title", "text", true], ["message", "Message", "textarea", true], ["category", "Category", "select", true, ["General", "Membership", "Training", "Schedule"]], ["published_at", "Publish at", "datetime-local"], ["expires_at", "Expires at", "datetime-local"], ["is_active", "Active", "select", true, ["true", "false"]]], columns: [["notification_id", "ID"], ["member_name", "Member / all"], ["title", "Title"], ["category", "Category"], ["published_at", "Publish at"], ["expires_at", "Expires at"], ["is_active", "Active"]] },

  gymSettings: { title: "Gym Settings", endpoint: "/gym-settings/", id: "setting_id", fields: [["key", "Setting key", "text", true], ["value", "Setting value", "textarea"], ["description", "Description", "text"]], columns: [["setting_id", "ID"], ["key", "Key"], ["value", "Value"], ["description", "Description"], ["updated_at", "Last updated"]] },

  trainers: { title: "Trainers", endpoint: "/trainers/", id: "trainer_id", fields: [["trainer_name", "Trainer name", "text", true], ["email", "Email", "email"], ["phone", "Phone", "text"], ["specialization", "Specialization", "text"], ["experience", "Experience (years)", "number"], ["status", "Status", "select", false, ["Active", "Inactive"]]], columns: [["trainer_id", "ID"], ["trainer_name", "Trainer"], ["email", "Email"], ["specialization", "Specialization"], ["experience", "Experience"], ["status", "Status"]] },

  memberships: { title: "Membership plans", endpoint: "/memberships/", id: "id", fields: [["name", "Plan name", "text", true], ["duration_days", "Duration (days)", "number", true], ["price", "Price", "number", true], ["description", "Description", "textarea"], ["is_active", "Active", "select", true, ["true", "false"]]], columns: [["id", "ID"], ["name", "Plan"], ["duration_days", "Days"], ["price", "Price"], ["is_active", "Active"]] },

  attendance: { title: "Attendance", endpoint: "/attendance/", id: "attendance_id", fields: [["member_id", "Member ID", "number", true], ["visit_date", "Date", "date", true], ["in_time", "Check in", "time"], ["out_time", "Check out", "time"], ["status", "Status", "select", true, ["Present", "Absent", "Late"]]], columns: [["attendance_id", "ID"], ["full_name", "Member"], ["visit_date", "Date"], ["in_time", "Check in"], ["out_time", "Check out"], ["status", "Status"]] },

  payments: { title: "Payments", endpoint: "/payments/", id: "id", fields: [["member_id", "Member ID", "number", true], ["amount", "Amount", "number", true], ["payment_date", "Payment date", "date", true], ["method", "Method", "select", true, ["Cash", "Card", "Bank transfer", "UPI"]], ["reference", "Receipt / reference", "text", true], ["status", "Status", "select", true, ["Paid", "Pending", "Failed"]]], columns: [["id", "ID"], ["member_name", "Member"], ["amount", "Amount"], ["payment_date", "Date"], ["method", "Method"], ["reference", "Reference"], ["status", "Status"]] },

  workouts: { title: "Workout Plan Management", endpoint: "/workouts/", id: "workout_plan_id", fields: [["title", "Plan title", "text", true], ["trainer_id", "Trainer ID", "number"], ["goal", "Fitness goal", "text"], ["difficulty_level", "Experience level", "select", false, ["Beginner", "Intermediate", "Advanced"]], ["duration_days", "Plan duration (days)", "number"], ["description", "Plan summary", "textarea"], ["weekly_schedule", "Weekly schedule (JSON)", "textarea"], ["trainer_instructions", "Trainer instructions", "textarea"]], columns: [["workout_plan_id", "ID"], ["title", "Plan"], ["goal", "Goal"], ["difficulty_level", "Level"], ["duration_days", "Days"]] },

  diets: { title: "Diet Plan Management", endpoint: "/diets/", id: "diet_plan_id", fields: [["plan_name", "Plan name", "text", true], ["goal", "General nutrition focus", "text"], ["daily_calories", "Daily calorie target (kcal)", "number"], ["description", "Plan summary", "textarea"], ["meals", "Meals (JSON)", "textarea"], ["hydration_guidance", "Hydration guidance", "textarea"], ["additional_notes", "Nutrition professional notes", "textarea"]], columns: [["diet_plan_id", "ID"], ["plan_name", "Plan"], ["goal", "Nutrition focus"], ["daily_calories", "Daily kcal"]] },

  memberDiets: { title: "Diet Plan Assignments", endpoint: "/memberDiets/", id: "member_diet_id", fields: [["member_id", "Member ID", "number", true], ["diet_plan_id", "Diet plan ID", "number", true], ["start_date", "Plan start date", "date"], ["end_date", "Plan end date", "date"], ["notes", "Trainer / nutritionist notes", "textarea"]], columns: [["member_diet_id", "ID"], ["member_name", "Member"], ["plan_name", "Plan"], ["start_date", "Start"], ["end_date", "End"]] },

  schedules: { title: "Trainer schedules", endpoint: "/schedules/", id: "schedule_id", fields: [["trainer_id", "Trainer ID", "number", true], ["schedule_date", "Date", "date", true], ["start_time", "Starts", "time"], ["end_time", "Ends", "time"], ["activity", "Activity", "text"]], columns: [["schedule_id", "ID"], ["trainer_name", "Trainer"], ["schedule_date", "Date"], ["start_time", "Starts"], ["end_time", "Ends"], ["activity", "Activity"]] },

};



function usePath() {

  const [path, setPath] = useState(window.location.pathname + window.location.search);

  useEffect(() => {

    const onPop = () => setPath(window.location.pathname + window.location.search);

    window.addEventListener("popstate", onPop);

    return () => window.removeEventListener("popstate", onPop);

  }, []);

  const navigate = useCallback((to, replace = false) => {

    if (replace) window.history.replaceState({}, "", to);

    else window.history.pushState({}, "", to);

    setPath(to);

    window.scrollTo({ top: 0, behavior: "smooth" });

  }, []);

  return [path, navigate];

}



function Link({ to, navigate, children, className = "", onClick, ...props }) {

  return <a {...props} href={to} className={className} onClick={event => { onClick?.(event); if (event.defaultPrevented) return; if (!event.metaKey && !event.ctrlKey && event.button === 0) { event.preventDefault(); navigate(to); } }}>{children}</a>;

}



function useReveal() {

  useEffect(() => {

    const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const supportsIntersectionObserver = "IntersectionObserver" in window;
    const observer = supportsIntersectionObserver && !reducedMotion
      ? new IntersectionObserver(entries => entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add("revealed");
          observer.unobserve(entry.target);
        }
      }), { threshold: 0.01, rootMargin: "0px 0px 24px 0px" })
      : null;

    const observeTree = node => {
      if (node.nodeType !== Node.ELEMENT_NODE) return;
      if (node.matches(".reveal:not(.revealed)")) {
        if (observer) observer.observe(node);
        else node.classList.add("revealed");
      }
      node.querySelectorAll(".reveal:not(.revealed)").forEach(element => {
        if (observer) observer.observe(element);
        else element.classList.add("revealed");
      });
    };

    observeTree(document.body);
    const mutations = new MutationObserver(records => records.forEach(record => {
      record.addedNodes.forEach(observeTree);
    }));
    mutations.observe(document.body, { childList: true, subtree: true });

    return () => {
      observer?.disconnect();
      mutations.disconnect();
    };

  }, []);

}



function Header({ navigate, active }) {

  const [menu, setMenu] = useState(false);

  return <header className="site-header"><Link to="/" navigate={navigate} className="brand"><span className="brand-mark">f</span><span><b>FITCORE</b><small>GYM MANAGEMENT</small></span></Link><button className="menu-toggle" aria-label="Toggle navigation" onClick={() => setMenu(!menu)}>☰</button><nav className={menu ? "main-nav open" : "main-nav"}>{navigation.map(([label, path]) => <Link key={path} to={path} navigate={navigate} className={active === path ? "active" : ""} onClick={() => setMenu(false)}>{label}</Link>)}</nav><div className="header-actions"><Link to="/login/member" navigate={navigate} className="button button-dark">Member Login</Link><Link to="/login/admin" navigate={navigate} className="button button-outline">Admin Login</Link></div></header>;

}



function Footer({ navigate }) { return <footer className="site-footer"><Link to="/" navigate={navigate} className="brand footer-brand"><span className="brand-mark">f</span><span><b>FITCORE</b><small>GYM MANAGEMENT</small></span></Link><p>Stronger starts here.</p><div>{navigation.filter(([, path]) => ["/about", "/features", "/equipment", "/contact"].includes(path)).map(([label, path]) => <Link key={path} to={path} navigate={navigate}>{label}</Link>)}</div><small>© {new Date().getFullYear()} FitCore</small></footer>; }



function SiteLayout({ navigate, active, children }) { return <><Header navigate={navigate} active={active} />{children}<Footer navigate={navigate} /></>; }



function HomePage({ navigate }) {

  useReveal();

  return <SiteLayout navigate={navigate} active="/"><main>

    <section className="hero" id="home"><div className="hero-copy"><span className="eyebrow">STRONGER · HEALTHIER · HAPPIER</span><h1>Transform your<br /><em>body &amp; mind</em></h1><p>Join a community that keeps you moving. Train with purpose, feel your best, and build progress that lasts.</p><div className="hero-actions"><Link to="/features" navigate={navigate} className="button button-primary">Explore features <span>→</span></Link><Link to="/demo" navigate={navigate} className="button button-play"><span className="play-icon">▶</span> Watch demo</Link></div><div className="proof"><div className="avatar-stack"><i>R</i><i>A</i><i>M</i><i>+</i></div><div><b>Good energy. Real progress.</b><small>Your next chapter starts here.</small></div><span className="stars">★★★★★</span></div></div><div className="hero-visual"><div className="hero-ring ring-a"/><div className="hero-ring ring-b"/><div className="hero-image"/><div className="hero-chip chip-top">✦ <span><b>Make it a habit</b><small>One workout at a time</small></span></div><div className="hero-chip chip-bottom">↗ <span><b>Your goals, in reach</b><small>Build a plan that fits you</small></span></div><div className="hero-caption">01 <span/> MOVE WITH PURPOSE</div></div></section>

    <div className="benefit-strip"><div>♧ <span>Modern equipment</span></div><div>♡ <span>Healthy lifestyle</span></div><div>♜ <span>Expert trainers</span></div><div>♧ <span>Supportive community</span></div></div>

    <section className="section home-about" id="about"><div className="section-kicker reveal">FITCORE, YOUR WAY</div><div className="section-heading reveal"><h2>A gym that moves<br />with <em>you.</em></h2><p>From the first hello to the personal best, FitCore makes it easier to feel at home, find your rhythm, and keep showing up.</p></div><div className="about-teaser reveal"><div className="about-photo"/><div className="about-quote"><span>“</span><h3>Progress looks different on everyone.</h3><p>Thoughtful coaching, welcoming spaces, and a community that cheers every step forward.</p><Link to="/about" navigate={navigate} className="text-link">A little about us →</Link></div></div></section>

    <section className="section feature-section" id="features"><div className="section-kicker reveal">EVERYTHING YOU NEED</div><div className="section-heading reveal"><h2>Good things happen<br />when you <em>show up.</em></h2><p>Find the people, plans, and support to keep your momentum going.</p></div><FeatureCards /><div className="center-link"><Link to="/features" navigate={navigate} className="text-link">Explore all features →</Link></div></section>

    <PricingSection navigate={navigate} />

    <section className="visit-band reveal"><div><span className="section-kicker">YOUR FIRST STEP</span><h2>Ready to feel<br /><em>the difference?</em></h2></div><Link to="/contact" navigate={navigate} className="button button-light">Let’s talk →</Link></section>

  </main></SiteLayout>;

}



function PricingSection({ navigate }) {

  const samplePlans = window.APP_CONFIG?.SAMPLE_MEMBERSHIP_PLANS || [];

  const [plans, setPlans] = useState(samplePlans);

  const [usingSampleRates, setUsingSampleRates] = useState(true);

  useEffect(() => {

    let mounted = true;

    api("/memberships/?is_active=true").then(result => {

      const activePlans = rowsOf(result).filter(plan => plan.is_active !== false);

      if (mounted && activePlans.length) { setPlans(activePlans); setUsingSampleRates(false); }

    }).catch(() => {});

    return () => { mounted = false; };

  }, []);

  const formatPrice = value => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(Number(value || 0));

  const planFeatures = plan => {
    const name = plan.name.toLowerCase();
    if (name.includes("premium")) return ["Unlimited gym access", "Group fitness classes", "Monthly trainer check-in", "Locker facility"];
    if (name.includes("performance")) return ["Unlimited gym access", "Personalized workout plan", "Weekly trainer check-in", "Priority class booking"];
    if (name.includes("annual")) return ["12 months of gym access", "Group fitness classes", "Quarterly progress review", "Best value for committed training"];
    return ["Gym access during staffed hours", "Fitness orientation", "Community classes", "Progress tracking"];
  };

  const isPremium = plan => /premium/i.test(plan.name);

  const orderedPlans = [...plans].sort((a, b) => {
    const order = ["basic", "premium", "annual", "performance"];
    const rank = name => { const index = order.indexOf(name.toLowerCase().replace(" plan", "")); return index < 0 ? order.length : index; };
    return rank(a.name) - rank(b.name);
  });

  return <section className="section pricing-section" id="membership"><div className="section-kicker reveal">MEMBERSHIP OPTIONS</div><div className="section-heading reveal"><h2>Find the plan<br />that fits <em>your pace.</em></h2><p>Simple options to help you get moving. Choose a membership that fits your goals.</p></div>{orderedPlans.length ? <><div className="pricing-grid">{orderedPlans.map((plan, index) => <article className={`pricing-card reveal ${isPremium(plan) ? "pricing-featured" : ""}`} key={plan.id || plan.name} style={{ "--delay": `${index * 100}ms` }}>{isPremium(plan) && <span className="pricing-popular">POPULAR</span>}<span className="pricing-label">{isPremium(plan) ? "BEST FOR MOST MEMBERS" : "MEMBERSHIP PLAN"}</span><h3>{plan.name}</h3>{plan.description && <p>{plan.description}</p>}<div className="pricing-amount"><strong>{formatPrice(plan.price)}</strong><span>/{Number(plan.duration_days) >= 360 ? "year" : Number(plan.duration_days) >= 28 ? `${Math.round(Number(plan.duration_days) / 30)} month${Math.round(Number(plan.duration_days) / 30) > 1 ? "s" : ""}` : `${plan.duration_days} days`}</span></div><ul>{planFeatures(plan).map(feature => <li key={feature}>{feature}</li>)}</ul><Link to={`/contact?plan=${encodeURIComponent(plan.name)}`} navigate={navigate} className={isPremium(plan) ? "button button-primary pricing-action" : "button button-outline pricing-action"}>Ask about this plan <span>→</span></Link></article>)}</div>{usingSampleRates && <p className="pricing-note">Sample fees shown. Add or update active plans in the admin dashboard to publish your current rates.</p>}</> : <div className="pricing-empty reveal"><b>Plans tailored to your goals.</b><span>Contact us for current membership fees.</span><Link to="/contact" navigate={navigate} className="text-link">Ask about pricing →</Link></div>}</section>;

}



const featureData = [

  ["⌁", "TRAIN", "Room to move", "Modern equipment and dedicated spaces for strength, cardio, and everything between.", "violet"],

  ["✳", "LEARN", "Coaching that clicks", "Experienced trainers listen to your goals and help build a plan that feels right.", "peach"],

  ["♡", "THRIVE", "People in your corner", "Find a welcoming community that makes every visit feel easier and more fun.", "blue"],

  ["↗", "PROGRESS", "Celebrate your wins", "Keep memberships, workouts, and milestones organized as you build healthy habits.", "green"],

];

function FeatureCards() { return <div className="feature-grid">{featureData.map(([icon, label, title, detail, color], index) => <article className={`feature-card reveal ${color}`} key={title} style={{ "--delay": `${index * 80}ms` }}><span className="feature-icon">{icon}</span><small>0{index + 1} / {label}</small><h3>{title}</h3><p>{detail}</p></article>)}</div>; }



function AboutPage({ navigate }) { useReveal(); return <SiteLayout navigate={navigate} active="/about"><main className="inner-page about-page"><section className="inner-hero inner-hero-split about-hero"><div className="inner-hero-copy reveal"><span className="section-kicker">ABOUT FITCORE</span><h1>Fitness for the<br /><em>whole you.</em></h1><p>We believe a great gym is built around people. FitCore brings coaching, equipment, and community together to help every member find their version of stronger.</p></div><div className="inner-hero-media reveal"><img src="https://images.unsplash.com/photo-1517836357463-d25dfeac3438?auto=format&fit=crop&w=1100&q=85" alt="Athlete lifting weights in a professional gym" loading="eager" /></div></section><section className="about-story"><div className="story-image reveal"/><div className="story-copy reveal"><span className="section-kicker">OUR APPROACH</span><h2>Good habits grow<br />in good company.</h2><p>Whether you’re starting from scratch or reaching for a new goal, our trainers and members make space for your journey. We focus on practical progress, thoughtful coaching, and an environment where you feel welcome every time you walk in.</p><Link to="/contact" navigate={navigate} className="button button-primary">Visit FitCore →</Link></div></section><section className="values-row"><div className="reveal"><b>01</b><h3>Meet you where you are</h3><p>Your goals are personal. Your plan should be too.</p></div><div className="reveal"><b>02</b><h3>Make progress sustainable</h3><p>Small, steady steps can take you a long way.</p></div><div className="reveal"><b>03</b><h3>Grow together</h3><p>Good people make it easier to keep showing up.</p></div></section></main></SiteLayout>; }



function FeaturesPage({ navigate }) { useReveal(); return <SiteLayout navigate={navigate} active="/features"><main className="inner-page features-page"><section className="inner-hero inner-hero-split features-hero"><div className="inner-hero-copy reveal"><span className="section-kicker">THE FITCORE EXPERIENCE</span><h1>Everything you<br />need to <em>find your fit.</em></h1><p>Train, get support, and stay organized with a gym experience designed to help you keep moving.</p></div><div className="inner-hero-media reveal"><img src="https://images.unsplash.com/photo-1583454110551-21f2fa2afe61?auto=format&fit=crop&w=1100&q=85" alt="Athlete training with weights in a modern gym" loading="eager" /></div></section><FeatureCards /><section className="feature-detail"><div className="reveal"><span className="section-kicker">MORE THAN A WORKOUT</span><h2>Progress is a team effort.</h2><p>Expert coaching, carefully maintained equipment, and the right support turn good intentions into routines that stick.</p><Link to="/contact" navigate={navigate} className="button button-primary">Ask us a question →</Link></div><div className="feature-detail-art reveal"><div className="detail-orbit"/><div className="detail-stat"><small>SHOW UP</small><strong>Feel good.</strong><span>Repeat tomorrow.</span></div></div></section></main></SiteLayout>; }



function ContactDetails() {

  const config = window.APP_CONFIG || {};

  return <div className="contact-info">

    <div><span className="contact-icon">✉</span><span><small>EMAIL</small>{config.CONTACT_EMAIL ? <a href={`mailto:${config.CONTACT_EMAIL}`}>{config.CONTACT_EMAIL}</a> : "Send us a message using the form"}</span></div>

    <div><span className="contact-icon">☎</span><span><small>PHONE</small>{config.CONTACT_PHONE ? <a href={`tel:${config.CONTACT_PHONE.replace(/[^+\d]/g, "")}`}>{config.CONTACT_PHONE}</a> : "Call details coming soon"}</span></div>

    <div><span className="contact-icon">⌖</span><span><small>VISIT</small>{config.CONTACT_ADDRESS || "Ask us for directions to the gym"}</span></div>

    {config.CONTACT_HOURS && <div><span className="contact-icon">◷</span><span><small>OPENING HOURS</small>{config.CONTACT_HOURS}</span></div>}

  </div>;

}



function newSubmissionId() { return globalThis.crypto?.randomUUID?.() || "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, char => { const value = Math.random() * 16 | 0; return (char === "x" ? value : (value & 3 | 8)).toString(16); }); }



function ContactPage({ navigate }) {

  const [busy, setBusy] = useState(false); const [message, setMessage] = useState(""); const [submissionId, setSubmissionId] = useState(newSubmissionId);
  const selectedPlan = new URLSearchParams(window.location.search).get("plan");

  async function submit(event) { event.preventDefault(); if (busy) return; const form = event.currentTarget; setBusy(true); setMessage(""); const data = Object.fromEntries(new FormData(form)); try { await api("/contact/", { method: "POST", body: JSON.stringify(data) }); form.reset(); setSubmissionId(newSubmissionId()); setMessage("Your message was emailed to the gym. Thank you for reaching out."); } catch (error) { setMessage(error.message); } finally { setBusy(false); } }

  useReveal();

  return <SiteLayout navigate={navigate} active="/contact"><main className="inner-page contact-page"><section className="contact-intro reveal"><span className="section-kicker">WE’RE HERE FOR YOU</span><h1>Let’s start<br />a <em>conversation.</em></h1><p>Curious about memberships, training, or your first visit? Send us a note and the team will be in touch.</p><ContactDetails /></section><form className="contact-form reveal" onSubmit={submit} onChange={() => setSubmissionId(newSubmissionId())}><strong>GET IN TOUCH</strong><small>Your message is sent directly to the FitCore team.</small><input type="hidden" name="submission_id" value={submissionId} /><label className="contact-trap" aria-hidden="true">Leave this field empty<input name="website" tabIndex="-1" autoComplete="off" /></label><label>Full name<input name="name" autoComplete="name" required minLength="2" maxLength="120" placeholder="Alex Morgan" /></label><label>Email address<input name="email" autoComplete="email" type="email" required maxLength="254" placeholder="alex@example.com" /></label><label>Phone number<input name="phone" autoComplete="tel" type="tel" required minLength="7" maxLength="32" placeholder="Your phone number" /></label><label>Subject<select name="subject" required defaultValue={selectedPlan ? "Membership question" : ""}><option value="" disabled>Choose a subject</option><option>Membership question</option><option>Personal training</option><option>First visit</option><option>Other</option></select></label><label>Message / Query<textarea name="message" rows="5" required minLength="10" maxLength="10000" placeholder="How can we help you?" defaultValue={selectedPlan ? `I'm interested in the ${selectedPlan}. Please share more details.` : ""} /></label><button className="button button-primary" disabled={busy}>{busy ? "Sending your message…" : "Send message →"}</button>{message && <p className={message.startsWith("Your message was emailed") ? "form-success" : "form-error"} role="status">{message}</p>}</form></main></SiteLayout>;

}



function DemoPage({ navigate }) {

  const video = window.APP_CONFIG?.DEMO_VIDEO_URL || "/assets/fitcore-product-walkthrough.webm";
  const poster = "/assets/fitcore-demo-poster.jpg";
  const videoRef = React.useRef(null);
  const [playing, setPlaying] = useState(false);

  useReveal();

  return <SiteLayout navigate={navigate} active="/demo"><main className="inner-page demo-page"><section className="inner-hero reveal"><span className="section-kicker">THE FITCORE PLATFORM</span><h1>See FitCore<br /><em>in action.</em></h1><p>Follow a member and gym administrator through the real FitCore experience, from training plans to daily operations.</p></section><div className="demo-player demo-video-player reveal"><video ref={videoRef} controls playsInline preload="metadata" poster={poster} src={video} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)}>Your browser does not support HTML video.</video>{!playing && <button className="demo-video-play" type="button" aria-label="Play FitCore product walkthrough" onClick={() => videoRef.current?.play().catch(() => setPlaying(false))}>▶</button>}</div></main></SiteLayout>;

}



function AuthPage({ navigate, role, mode = "login", query = "" }) {

  const [busy, setBusy] = useState(false); const [error, setError] = useState(""); const [notice, setNotice] = useState(""); const [showPassword, setShowPassword] = useState(false);
  const googleButtonRef = useRef(null);

  const isReset = mode === "reset"; const isConfirm = mode === "confirm"; const isRegister = mode === "register";

  useEffect(() => {
    if (role !== "member" || isRegister || isReset || isConfirm) return undefined;
    let cancelled = false;

    async function mountGoogleButton() {
      try {
        const { client_id: clientId } = await api("/auth/google/config/");
        if (!clientId) throw new Error("Google sign-in is not configured. Add GOOGLE_CLIENT_ID to the backend .env file.");
        if (!window.google?.accounts?.id) {
          let script = document.querySelector("script[data-google-identity]");
          if (!script) {
            script = document.createElement("script");
            script.src = "https://accounts.google.com/gsi/client";
            script.async = true;
            script.defer = true;
            script.dataset.googleIdentity = "true";
            document.head.appendChild(script);
          }
          await new Promise((resolve, reject) => {
            if (window.google?.accounts?.id) return resolve();
            script.addEventListener("load", resolve, { once: true });
            script.addEventListener("error", reject, { once: true });
          });
        }
        if (cancelled || !googleButtonRef.current) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: async response => {
            if (!response.credential) { setError("Google did not return a sign-in credential. Please try again."); return; }
            setBusy(true); setError("");
            try {
              const data = await api("/auth/google/", { method: "POST", body: JSON.stringify({ credential: response.credential }) });
              if (data.user?.role !== "member") throw new Error("Google sign-in is available for member accounts only.");
              saveSession(data);
              navigate("/member", true);
            } catch (authError) {
              setError(authError.message || "Google sign-in failed. Please try again.");
            } finally { setBusy(false); }
          },
        });
        window.google.accounts.id.renderButton(googleButtonRef.current, { theme: "outline", size: "large", shape: "rectangular", text: "continue_with", width: Math.min(360, googleButtonRef.current.clientWidth || 320), logo_alignment: "left" });
      } catch (loadError) {
        if (!cancelled) setError(loadError.message || "Google sign-in could not be loaded.");
      }
    }

    mountGoogleButton();
    return () => { cancelled = true; };
  }, [role, isRegister, isReset, isConfirm, navigate]);

  async function submit(event) { event.preventDefault(); setBusy(true); setError(""); setNotice(""); const form = event.currentTarget; const payload = Object.fromEntries(new FormData(form));

    try {

      if (isRegister) { const data = await api("/auth/register/", { method: "POST", body: JSON.stringify(payload) }); saveSession(data); navigate("/member", true); return; }

      if (isReset) { await api("/auth/password-reset/", { method: "POST", body: JSON.stringify(payload) }); setNotice("If that member account exists, reset instructions have been sent to its email address."); form.reset(); return; }

      if (isConfirm) { await api("/auth/password-reset/confirm/", { method: "POST", body: JSON.stringify({ token: new URLSearchParams(query).get("token"), password: payload.password }) }); setNotice("Your password has been reset. You can sign in now."); return; }

      const data = await api(role === "admin" ? "/auth/admin/login/" : "/auth/login/", { method: "POST", body: JSON.stringify(payload) });

      if (data.user?.role !== role) throw new Error(role === "admin" ? "Access denied. Only authorized administrators can log in here." : "Use the Admin Login page for administrator accounts.");

      saveSession(data); navigate(role === "admin" ? "/admin" : "/member", true);

    } catch (e) { setError(e.message); } finally { setBusy(false); }

  }

  const title = isRegister ? "Create your member account" : isReset ? "Reset your password" : isConfirm ? "Choose a new password" : role === "admin" ? "Admin login" : "Member login";

  return <main className="auth-screen"><div className="auth-side"><Link to="/" navigate={navigate} className="brand"><span className="brand-mark">f</span><span><b>FITCORE</b><small>GYM MANAGEMENT</small></span></Link><div><span className="section-kicker">YOUR NEXT CHAPTER</span><h1>Stronger<br /><em>starts here.</em></h1><p>Log in to keep your progress moving.</p></div><Link to="/" navigate={navigate} className="auth-back">&larr; Back to FitCore</Link><a className="auth-photo-credit" href="https://commons.wikimedia.org/wiki/File:Personal_Training_at_a_Gym_-_Cable_Crossover.JPG" target="_blank" rel="noreferrer">Photo: LocalFitness Australia / Wikimedia Commons (CC BY-SA 3.0)</a></div><section className="auth-card"><Link to="/" navigate={navigate} className="mobile-auth-brand">‹ FitCore</Link><div className="section-kicker">{isRegister ? "JOIN THE COMMUNITY" : isReset || isConfirm ? "ACCOUNT RECOVERY" : role === "admin" ? "GYM ADMINISTRATION" : "MEMBER ACCESS"}</div><h2>{title}</h2><p className="auth-subtitle">{isRegister ? "Create an account to view your membership and training." : isReset ? "We’ll email you a secure one-time reset link." : isConfirm ? "Reset links expire after 30 minutes." : role === "admin" ? "Sign in with your Django administrator account." : "Use the email address and password for your member account."}</p><form onSubmit={submit}>

    {isRegister && <label>Full name<input name="full_name" autoComplete="name" required maxLength="100" /></label>}

    {!isConfirm && <label>Email address<input name="email" type="email" autoComplete="email" required /></label>}

    {(!isReset) && <label>Password<span className="auth-password-control"><input name="password" type={showPassword ? "text" : "password"} autoComplete={isRegister ? "new-password" : "current-password"} required minLength={isRegister || isConfirm ? 10 : 1} /><button type="button" className="auth-password-toggle" aria-label={showPassword ? "Hide password" : "Show password"} aria-pressed={showPassword} onClick={() => setShowPassword(value => !value)}><svg viewBox="0 0 24 24" aria-hidden="true">{showPassword ? <><path d="M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8" /><path d="M9.9 5.2A10.8 10.8 0 0 1 12 5c5.2 0 8.5 4.6 9.5 6.4a1.2 1.2 0 0 1 0 1.2 14 14 0 0 1-3.1 3.6M6.2 6.2a14 14 0 0 0-3.7 5.2 1.2 1.2 0 0 0 0 1.2C3.5 14.4 6.8 19 12 19a10.7 10.7 0 0 0 3-.4" /></> : <><path d="M2.5 12s3.3-6 9.5-6 9.5 6 9.5 6-3.3 6-9.5 6-9.5-6-9.5-6Z" /><circle cx="12" cy="12" r="2.6" /></>}</svg></button></span></label>}

    {error && <p className="form-error" role="alert">{error}</p>}{notice && <p className="form-success" role="status">{notice}</p>}

    <button className="button button-primary auth-submit" disabled={busy}>{busy ? "Please wait…" : isRegister ? "Create account →" : isReset ? "Send reset link →" : isConfirm ? "Update password →" : "Sign in →"}</button>

  </form>

  {role === "member" && !isRegister && !isReset && !isConfirm && <div className="google-login"><div className="google-login-divider"><span>or continue with</span></div><div className="google-login-button" ref={googleButtonRef} aria-label="Sign in with Google" /></div>}

  {!isRegister && !isReset && !isConfirm && role === "member" && <Link className="auth-minor" to="/register" navigate={navigate}>New to FitCore? Create an account</Link>}

  {role === "member" && !isConfirm && <Link className="auth-minor" to={isReset ? "/login/member" : "/password-reset"} navigate={navigate}>{isReset ? "Back to member login" : "Forgot password?"}</Link>}

  <Link className="auth-switch" to={role === "admin" ? "/login/member" : "/login/admin"} navigate={navigate}>{role === "admin" ? "Member login" : "Administrator? Admin login"}</Link>

  </section></main>;

}



const adminNav = [["overview", "Overview", "⌂"], ["members", "Members", "♧"], ["memberProfiles", "Member Profiles", "◉"], ["memberProgress", "Fitness Progress", "↗"], ["trainers", "Trainers", "♜"], ["memberships", "Membership plans", "◇"], ["attendance", "Attendance Records", "◷"], ["payments", "Payments", "$"], ["workouts", "Workout Plan Management", "⌁"], ["diets", "Diet Plan Management", "♡"], ["equipment", "Equipment", "⚙"], ["schedules", "Schedules", "▦"], ["gymNotifications", "Notifications", "♧"], ["gymSettings", "Gym Settings", "⚙"], ["contactMessages", "Contact Messages", "✉"], ["reports", "Reports", "▤"]];

function AdminSectionTabs({ label, options, selected, onSelect }) {
  return <div className="report-tabs" role="group" aria-label={label}>{options.map(([key, title]) => <button key={key} type="button" className={selected === key ? "active" : ""} aria-pressed={selected === key} onClick={() => onSelect(key)}>{title}</button>)}</div>;
}

function DietManagement() {
  const [section, setSection] = useState("diets");
  return <ResourceManager key={section} name={section} headerContent={<AdminSectionTabs label="Diet management sections" options={[["diets", "Diet Plans"], ["memberDiets", "Assignments"]]} selected={section} onSelect={setSection} />} />;
}

function EquipmentManagement() {
  const [section, setSection] = useState("inventory");
  const headerContent = <AdminSectionTabs label="Equipment management sections" options={[["inventory", "Inventory"], ["guide", "Equipment Guide"]]} selected={section} onSelect={setSection} />;
  return section === "inventory"
    ? <EquipmentInventoryManager headerContent={headerContent} />
    : <EquipmentManager headerContent={headerContent} />;
}

function AdminDashboard({ navigate }) {
  const user = getTokens().user;
  const [section, setSection] = useState("overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    function closeOnEscape(event) { if (event.key === "Escape") setSidebarOpen(false); }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, []);

  async function signOut() { await logout(); navigate("/login/admin", true); }

  return <div className={`admin-app${sidebarOpen ? " sidebar-open" : ""}`}>
    <button className="admin-edge-trigger" aria-label="Open dashboard menu" tabIndex={-1} onMouseEnter={() => setSidebarOpen(true)} />
    {sidebarOpen && <button className="admin-sidebar-backdrop" aria-label="Close dashboard menu" onClick={() => setSidebarOpen(false)} />}
    <aside className={sidebarOpen ? "admin-sidebar open" : "admin-sidebar"} onMouseLeave={() => setSidebarOpen(false)}>
      <button className="admin-sidebar-close" aria-label="Close dashboard menu" onClick={() => setSidebarOpen(false)}>&#215;</button>
      <Link to="/" navigate={navigate} className="brand"><span className="brand-mark">f</span><span><b>FITCORE</b><small>ADMIN WORKSPACE</small></span></Link>
      <div className="admin-label">MANAGEMENT</div>
      <nav>{adminNav.map(([key, label, icon]) => <button key={key} className={section === key ? "selected" : ""} onClick={() => setSection(key)}><span>{icon}</span>{label}</button>)}</nav>
      <div className="sidebar-user"><i>{(user?.username || "A")[0].toUpperCase()}</i><span><b>{user?.username || "Administrator"}</b><small>Gym Administrator</small></span><button title="Sign out" onClick={signOut}>&#x21A9;</button></div>
    </aside>
    <main className={section === "overview" ? "admin-main admin-main-overview" : "admin-main"}>
      <header className="admin-topbar"><button className="admin-menu" aria-label={sidebarOpen ? "Close dashboard menu" : "Open dashboard menu"} aria-expanded={sidebarOpen} onClick={() => setSidebarOpen(value => !value)}>{sidebarOpen ? <span aria-hidden="true">&#215;</span> : <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16" /></svg>}</button><div><small>FITCORE / ADMIN</small><h1>{adminNav.find(x => x[0] === section)?.[1]}</h1></div><button className="button button-outline" onClick={signOut}>Log out</button></header>
      {section === "overview" ? <AdminOverview setSection={setSection} /> : section === "reports" ? <Reports /> : section === "contactMessages" ? <ContactMessages /> : section === "equipment" ? <EquipmentManagement /> : section === "diets" ? <DietManagement /> : section === "attendance" ? <AttendanceManagement /> : <ResourceManager key={section} name={section} />}
    </main>
  </div>;
}
function AdminOverview({ setSection }) {

  const [data, setData] = useState(null); const [error, setError] = useState("");
  const [chartKey, setChartKey] = useState(0);
  const [reminders, setReminders] = useState([]); const [reminderError, setReminderError] = useState(""); const [remindersBusy, setRemindersBusy] = useState(true);

  const load = useCallback(() => api("/dashboard/").then(result => { setData(result); setChartKey(key => key + 1); }).catch(e => setError(e.message)), []);
  const loadReminders = useCallback(async () => { setRemindersBusy(true); setReminderError(""); try { setReminders(rowsOf(await api("/member-plan-reminders/"))); } catch (e) { setReminderError(e.message); } finally { setRemindersBusy(false); } }, []);

  useEffect(() => { load(); loadReminders(); }, [load, loadReminders]);

  const cards = data ? [["Total members", data.totalMembers, "All registered members"], ["Active members", data.activeMembers, "Current active status"], ["Inactive members", data.inactiveMembers, "Need a follow-up"], ["Total trainers", data.totalTrainers, "On your team"], ["Revenue", money(data.totalRevenue), "Payments received"], ["Pending payments", money(data.pendingPayments), "Awaiting payment"], ["Expiring soon", data.expiringSoon, "Next 30 days"], ["Today's check-ins", data.todayAttendance, "Visits recorded today"]] : [];

  return <div className="admin-content admin-overview">
    <div className="admin-welcome">
      <div>
        <span className="section-kicker">OVERVIEW</span>
        <h2><span>Good to see <em>you.</em></span><span className="admin-welcome-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M6.5 6.5v11m11-11v11M3.5 9v6m17-6v6M6.5 12h11" /></svg></span></h2>
        <p>Your gym, at a glance. Updated from your database.</p>
      </div>
      <button className="button button-outline" onClick={load}><span className="refresh-icon" aria-hidden="true">↻</span> Refresh</button>
    </div>
    {error && <p className="form-error">{error}</p>}
    <div className="stats-grid" aria-busy={!data && !error}>
      {data ? cards.map(([label, value, note], index) => <article key={label} className="stat-card" style={{ animationDelay: `${index * 55}ms` }}><small>{label}</small><strong><AnimatedStatValue value={value} /></strong><span>{note}</span></article>) : !error && Array.from({ length: 8 }, (_, index) => <article key={index} className="stat-card stat-card-skeleton" aria-hidden="true"><i /><i /><i /></article>)}
    </div>
    <div className="overview-grid">
      <section className="panel attendance-panel">
        <div className="panel-heading"><div><h3>Attendance overview</h3><p>Recent check-ins by day</p></div><button className="text-button" onClick={() => setSection("attendance")}>View attendance →</button></div>
        {data?.attendanceOverview?.length ? <div className="bar-chart" key={chartKey} role="group" aria-label="Attendance totals by day">{data.attendanceOverview.map((item, index) => { const day = new Date(item.date).toLocaleDateString(undefined, { weekday: "short" }); const tooltip = `${item.total} ${Number(item.total) === 1 ? "visit" : "visits"} · ${new Date(item.date).toLocaleDateString()}`; return <div key={`${item.date}-${index}`} className="bar-chart-column" data-tooltip={tooltip} title={tooltip} aria-label={tooltip} tabIndex={0}><div className="bar-track"><i style={{ height: `${Math.min(100, Math.max(8, item.total * 7))}%`, "--bar-index": index }} /></div><small className="bar-chart-value">{item.total}</small><small className="bar-chart-day">{day}</small></div>; })}</div> : !data && !error ? <div className="chart-skeleton" aria-hidden="true">{Array.from({ length: 7 }, (_, index) => <i key={index} style={{ "--skeleton-index": index }} />)}</div> : <div className="empty-state">Attendance totals will appear here when visits are recorded.</div>}
      </section>
      <section className="panel recent-panel">
        <div className="panel-heading"><div><h3>Recent check-ins</h3><p>Latest attendance records</p></div></div>
        {!data && !error ? Array.from({ length: 3 }, (_, index) => <div className="recent-row recent-row-skeleton" key={index} aria-hidden="true"><i /><span><b /><small /></span><strong /></div>) : data?.recentAttendance?.length ? data.recentAttendance.map(item => <div className="recent-row" key={item.attendance_id}><i>{(item.full_name || "M")[0]}</i><span><b>{item.full_name}</b><small>{item.visit_date} · {item.in_time || "Time not recorded"}</small></span><strong className="badge">{item.status}</strong></div>) : <div className="empty-state">No attendance records yet.</div>}
      </section>
    </div>
    <section className="panel recent-panel admin-recent-members">
      <div className="panel-heading"><div><h3>Recent member registrations</h3><p>Latest member records from the database</p></div><button className="text-button" onClick={() => setSection("members")}>Manage members</button></div>
      {data?.recentMembers?.length ? data.recentMembers.map(member => <div className="recent-row" key={member.member_id}><i>{(member.full_name || "M")[0]}</i><span><b>{member.full_name}</b><small>{member.email || "Email not recorded"} · Joined {member.join_date || "date not recorded"}</small></span><strong className="badge">{member.status || "Unknown"}</strong></div>) : <div className="empty-state">No member registrations are recorded yet.</div>}
    </section>
    <section className="panel plan-reminder-panel">
      <div className="panel-heading"><div><h3>Week 1 plan review</h3><p>Active starter plans assigned at least 7 days ago and not yet replaced</p></div><button className="text-button" onClick={loadReminders} disabled={remindersBusy}>Refresh</button></div>
      {reminderError ? <p className="form-error">{reminderError}</p> : remindersBusy ? <p className="empty-state">Checking member plans…</p> : reminders.length ? <div className="plan-reminder-list">{reminders.map(member => <article key={member.member_id}><span><b>{member.full_name}</b><small>Member since {member.join_date || "date not recorded"}</small></span><span className="plan-reminder-needs">Review: {[member.needs_diet_review && "Diet plan", member.needs_workout_review && "Workout plan"].filter(Boolean).join(" · ")}</span><button className="text-button" onClick={() => setSection("diets")}>Open Diet Plan Management →</button></article>)}</div> : <p className="empty-state">No Week 1 plans are due for review right now.</p>}
    </section>
  </div>;

}



function money(value) { const n = Number(value || 0); return new Intl.NumberFormat(undefined, { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(n); }

function AnimatedStatValue({ value }) {
  const match = typeof value === "string" ? value.match(/^([^0-9-]*)(-?\d[\d,]*(?:\.\d+)?)(.*)$/) : null;
  const target = typeof value === "number" ? value : match ? Number(match[2].replace(/,/g, "")) : Number.NaN;
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    if (!Number.isFinite(target)) { setDisplay(value); return; }
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) { setDisplay(value); return; }

    const prefix = match?.[1] || "";
    const suffix = match?.[3] || "";
    const duration = 850;
    let startTime;
    let previousValue = -1;
    let frame;

    function update(timestamp) {
      if (startTime === undefined) startTime = timestamp;
      const progress = Math.min(1, (timestamp - startTime) / duration);
      const eased = 1 - (1 - progress) ** 3;
      const current = Math.round(target * eased);
      if (current !== previousValue || progress === 1) {
        setDisplay(progress === 1 ? value : `${prefix}${current.toLocaleString()}${suffix}`);
        previousValue = current;
      }
      if (progress < 1) frame = requestAnimationFrame(update);
    }

    setDisplay(typeof value === "number" ? 0 : `${prefix}0${suffix}`);
    frame = requestAnimationFrame(update);
    return () => cancelAnimationFrame(frame);
  }, [value]);

  return <>{display}</>;
}

function rowsOf(result) { return Array.isArray(result) ? result : result?.results || []; }
const DIET_EDITOR_MEALS = [["Breakfast", "breakfast"], ["Mid-morning", "mid_morning"], ["Lunch", "lunch"], ["Evening snack", "evening"], ["Dinner", "dinner"]];
const NUTRITION_FIELDS = [["calories_kcal", "Calories (kcal)"], ["protein_g", "Protein (g)"], ["carbohydrates_g", "Carbohydrates (g)"], ["fat_g", "Fat (g)"], ["fiber_g", "Fiber (g)"]];
const blankDietWeek = () => {
  const week = {};
  for (let index = 1; index <= 7; index += 1) week[`Day ${index}`] = Object.fromEntries(DIET_EDITOR_MEALS.map(([label]) => [label, { food_name: "", description: "", image_url: "", image_credit: "", image_source: "", nutrition: {} }]));
  return { week_1: week };
};
function normalizeDietWeek(value) {
  const template = blankDietWeek();
  const source = value?.week_1 && typeof value.week_1 === "object" ? value.week_1 : { "Day 1": value || {} };
  const normalized = { week_1: { ...template.week_1 } };
  for (const [day, menu] of Object.entries(source)) {
    if (!normalized.week_1[day] || !menu || typeof menu !== "object") continue;
    const meals = { ...normalized.week_1[day] };
    for (const [label] of DIET_EDITOR_MEALS) {
      const aliases = label === "Evening snack" ? ["evening", "eveningsnack"] : [label.toLowerCase().replace(/[^a-z]/g, "")];
      const valueForMeal = Object.entries(menu).find(([key]) => aliases.includes(key.toLowerCase().replace(/[^a-z]/g, "")))?.[1];
      if (valueForMeal == null) continue;
      meals[label] = typeof valueForMeal === "string" ? { ...meals[label], description: valueForMeal } : { ...meals[label], ...valueForMeal, nutrition: { ...(valueForMeal.nutrition || {}) } };
    }
    normalized.week_1[day] = meals;
  }
  return normalized;
}
function planJsonTemplate(key) { return key === "meals" ? blankDietWeek() : { Monday: [], Tuesday: [], Wednesday: [], Thursday: [], Friday: [], Saturday: [], Sunday: [] }; }

function DietMealEditor({ day, label, meal, planId, patchMeal }) {
  const [preview, setPreview] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const current = meal.image_url || meal.image_path || "";
  const image = preview || (current.startsWith("/media/") ? `${apiRoot.replace(/\/api\/?$/, "")}${current}` : current);
  async function upload(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const localPreview = URL.createObjectURL(file);
    setPreview(localPreview);
    setUploadError("");
    if (!planId) {
      setUploadError("Save the new diet plan first, then edit it to upload a photo.");
      return;
    }
    const body = new FormData();
    body.append("image", file);
    body.append("day", day);
    body.append("meal_label", label);
    body.append("meal_id", meal.meal_id || `${day.toLowerCase().replaceAll(" ", "-")}-${label.toLowerCase().replace(/[^a-z]+/g, "-")}`);
    setUploading(true);
    try {
      const saved = await api(`/diets/${planId}/meal-image/`, { method: "POST", body });
      patchMeal(label, { meal_id: saved.meal_id, image_url: saved.image_url, image_path: "" });
      URL.revokeObjectURL(localPreview);
      setPreview("");
    } catch (error) {
      setUploadError(error.message);
    } finally {
      setUploading(false);
    }
  }
  return <section className="diet-admin-meal" key={label}>
    <h4>{label}</h4>
    <div className="diet-admin-meal-fields">
      <label>Food name<input value={meal.food_name || ""} onChange={event => patchMeal(label, { food_name: event.target.value })} /></label>
      <label className="diet-admin-wide">Description<textarea rows={2} value={meal.description || ""} onChange={event => patchMeal(label, { description: event.target.value })} /></label>
      <label className="diet-admin-wide">Food image URL or media path<input value={current} onChange={event => { setPreview(""); patchMeal(label, { image_url: event.target.value, image_path: "" }); }} placeholder="https://… or /media/…" /></label>
      <label className="diet-admin-wide">Upload or replace photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={upload} disabled={uploading} /><small>JPEG, PNG or WebP · up to 8 MB · {uploading ? "Uploading…" : "Preview appears above"}</small></label>
      <label>Photo credit<input value={meal.image_credit || ""} onChange={event => patchMeal(label, { image_credit: event.target.value })} /></label>
      <label>Photo source URL<input value={meal.image_source || ""} onChange={event => patchMeal(label, { image_source: event.target.value })} /></label>
    </div>
    {image && <img className="diet-admin-image-preview" src={image} alt={`${meal.food_name || label} preview`} onError={event => { event.currentTarget.hidden = true; }} />}
    {uploadError && <p className="form-error">{uploadError}</p>}
    <div className="diet-admin-nutrition">{NUTRITION_FIELDS.map(([key, title]) => <label key={key}>{title}<input type="number" min="0" max="10000" step={key === "calories_kcal" ? "1" : "0.1"} value={meal.nutrition?.[key] ?? ""} onChange={event => patchMeal(label, { nutrition: { [key]: event.target.value === "" ? null : Number(event.target.value) } })} /></label>)}</div>
  </section>;
}

function DietWeekEditor({ value, onChange, planId }) {
  const data = normalizeDietWeek(value);
  const [day, setDay] = useState("Day 1");
  function patchMeal(label, patch) {
    const next = normalizeDietWeek(value);
    const meal = next.week_1[day][label];
    const slug = text => String(text || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    next.week_1[day][label] = { ...meal, meal_id: meal.meal_id || `${slug(day)}-${slug(label)}-${slug(meal.food_name)}`, ...patch, nutrition: { ...(meal.nutrition || {}), ...(patch.nutrition || {}) } };
    onChange(next);
  }
  return <div className="diet-admin-editor">
    <div className="diet-admin-day-tabs" role="tablist" aria-label="Edit diet menu by day">{Object.keys(data.week_1).map((item, index) => <button type="button" role="tab" aria-selected={day === item} className={day === item ? "active" : ""} key={item} onClick={() => setDay(item)}>Day {index + 1}</button>)}</div>
    <div className="diet-admin-meals">{DIET_EDITOR_MEALS.map(([label]) => <DietMealEditor key={`${day}-${label}`} day={day} label={label} meal={data.week_1[day][label]} planId={planId} patchMeal={patchMeal} />)}</div>
    <small>Nutrition values are estimates per serving. Review recipes and portions with a qualified nutrition professional.</small>
  </div>;
}



function ResourceManager({ name, headerContent }) {

  const definition = resourceDefinitions[name]; const [rows, setRows] = useState([]); const [busy, setBusy] = useState(true); const [error, setError] = useState(""); const [query, setQuery] = useState(""); const [page, setPage] = useState(1); const [editing, setEditing] = useState(null); const [saving, setSaving] = useState(false); const [notice, setNotice] = useState(""); const [assign, setAssign] = useState(null); const [plans, setPlans] = useState([]); const [assignPlan, setAssignPlan] = useState(""); const [programMember, setProgramMember] = useState(null); const [programForm, setProgramForm] = useState(null); const [dietOptions, setDietOptions] = useState([]); const [programWorkoutOptions, setProgramWorkoutOptions] = useState([]); const [programLoading, setProgramLoading] = useState(false); const [programSaving, setProgramSaving] = useState(false);

  const load = useCallback(async () => { setBusy(true); setError(""); try { setRows(rowsOf(await api(`${definition.endpoint}?search=${encodeURIComponent(query)}`))); } catch (e) { setError(e.message); } finally { setBusy(false); } }, [definition.endpoint, query]);

  useEffect(() => { const timer = setTimeout(load, 180); return () => clearTimeout(timer); }, [load]);
  useEffect(() => { setPage(1); }, [query]);

function localDateTimeInput(value) { const date = value ? new Date(value) : new Date(); return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}T${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`; }
  function startEdit(row = {}) {
    const value = name === "diets" ? { ...row, meals: normalizeDietWeek(row.meals || planJsonTemplate("meals")) }
      : name === "gymNotifications" ? { ...row, published_at: localDateTimeInput(row.published_at), expires_at: row.expires_at ? localDateTimeInput(row.expires_at) : "" }
        : row;
    setEditing(value);
    setError("");
  }

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    setSaving(true);
    setError("");
    const payload = Object.fromEntries(new FormData(form));
    try {
      for (const field of definition.fields) {
        const [key, , type] = field;
        if (type === "number" && payload[key] !== "") payload[key] = Number(payload[key]);
        if (key === "is_active") payload[key] = payload[key] === "true";
        if (["meals", "weekly_schedule"].includes(key)) {
          if (payload[key]?.trim()) {
            try { payload[key] = JSON.parse(payload[key]); }
            catch { throw new Error(`${key === "meals" ? "Meals" : "Weekly schedule"} must be valid JSON.`); }
          } else delete payload[key];
        } else if (payload[key] === "") {
          if (name === "diets" && key === "daily_calories") payload[key] = null;
          else if (name === "diets" && ["goal", "description", "hydration_guidance", "additional_notes"].includes(key)) payload[key] = "";
          else if (name === "memberProfiles") payload[key] = ["age", "height_cm", "body_weight_kg", "trainer_id"].includes(key) ? null : "";
          else if (name === "memberProgress") payload[key] = ["weight_kg", "body_fat_percent", "chest_cm", "waist_cm", "hips_cm", "workout_sessions_completed"].includes(key) ? null : "";
          else if (name === "gymNotifications" && ["member_id", "expires_at"].includes(key)) payload[key] = null;
          else if (name === "gymSettings" && ["value", "description"].includes(key)) payload[key] = "";
          else delete payload[key];
        }
      }
      await api(definition.endpoint + (editing[definition.id] ? `${editing[definition.id]}/` : ""), { method: editing[definition.id] ? "PUT" : "POST", body: JSON.stringify(payload) });
      setEditing(null);
      setNotice(editing[definition.id] ? "Changes saved." : "Record created.");
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  async function remove(row) { if (!window.confirm(`Delete this ${definition.title.toLowerCase().replace(/s$/, "")} record?`)) return; try { await api(`${definition.endpoint}${row[definition.id]}/`, { method: "DELETE" }); setNotice("Record deleted."); await load(); } catch (e) { setError(e.message); } }

  async function openAssign(member) { setAssign(member); setAssignPlan(""); try { setPlans(rowsOf(await api("/memberships/?is_active=true"))); } catch (e) { setError(e.message); } }

  async function saveAssignment(event) { event.preventDefault(); try { await api(`/members/${assign.member_id}/assign-membership/`, { method: "POST", body: JSON.stringify({ plan_id: Number(assignPlan) }) }); setAssign(null); setNotice("Membership assigned and expiry date updated."); await load(); } catch (e) { setError(e.message); } }

  async function openMemberProgram(member) {
    setProgramMember(member);
    setProgramForm(null);
    setProgramLoading(true);
    setError("");
    try {
      const [current, diets, workouts] = await Promise.all([
        api(`/members/${member.member_id}/plans/`),
        api("/diets/"),
        api("/workouts/"),
      ]);
      const dietRows = rowsOf(diets);
      const workoutRows = rowsOf(workouts);
      const date = new Date();
      const today = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
      setDietOptions(dietRows);
      setProgramWorkoutOptions(workoutRows);
      setProgramForm({
        diet_plan_id: String(current.diet?.plan_id || dietRows[0]?.diet_plan_id || ""),
        workout_plan_id: String(current.workout?.plan_id || workoutRows[0]?.workout_plan_id || ""),
        start_date: today,
        diet_notes: current.diet?.notes || "",
        workout_notes: current.workout?.notes || "",
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setProgramLoading(false);
    }
  }

  async function saveMemberProgram(event) {
    event.preventDefault();
    setProgramSaving(true);
    setError("");
    try {
      await api(`/members/${programMember.member_id}/plans/`, {
        method: "PUT",
        body: JSON.stringify({
          ...programForm,
          diet_plan_id: Number(programForm.diet_plan_id),
          workout_plan_id: Number(programForm.workout_plan_id),
        }),
      });
      setProgramMember(null);
      setNotice("Diet and workout plans updated. The review period starts from the selected date.");
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setProgramSaving(false);
    }
  }

  if (!definition) return null;
  const pageSize = 10; const visibleRows = rows.slice((page - 1) * pageSize, page * pageSize);

  return <div className="admin-content">{headerContent}<div className="resource-heading"><div><span className="section-kicker">GYM RECORDS</span><h2>{definition.title}</h2><p>Manage records stored in the FitCore database.</p></div>{name !== "memberProfiles" && <button className="button button-primary" onClick={() => startEdit()}>Add {definition.title.replace(/s$/, "")}</button>}</div>{name === "diets" && <div className="nutrition-safety-note">Plans are general guidance for professional review. Do not use this form to generate restrictive calorie targets, weight-loss prescriptions, or supplement plans. Review allergies, restrictions, age, and guardian involvement for minors with a qualified nutrition professional.</div>}{name === "workouts" && <div className="nutrition-safety-note">Use beginner-safe progressions, account for limitations, include recovery, and request trainer supervision. Schedules may use Monday-Sunday or Day 1-Day 7 keys and exercise objects (name, equipment, description, sets, reps_or_duration, rest, trainer_instructions).</div>}{name === "memberDiets" && <div className="nutrition-safety-note">Select a member’s assignment to review or replace both their diet and workout plan. Replacements end the current assignments and retain their history.</div>}{notice && <div className="notice-bar">{notice}<button onClick={() => setNotice("")}>×</button></div>}{error && <p className="form-error">{error}</p>}<section className="panel data-panel"><div className="table-toolbar"><input value={query} onChange={e => setQuery(e.target.value)} type="search" placeholder={`Search ${definition.title.toLowerCase()}…`} /><span>{rows.length} records</span></div><div className="table-scroll"><table className={name === "members" ? "members-admin-table" : undefined}><thead><tr>{definition.columns.map(([key, label]) => <th key={key}>{label}</th>)}<th>Actions</th></tr></thead><tbody>{busy ? <tr><td colSpan={definition.columns.length + 1} className="empty-state">Loading records…</td></tr> : rows.length ? visibleRows.map(row => <tr key={row[definition.id]}>{definition.columns.map(([key]) => <td key={key}>{["status", "is_active", "condition_status"].includes(key) ? <span className={`admin-table-status admin-status-${String(key === "is_active" ? (row[key] ? "active" : "inactive") : row[key]).toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>{key === "is_active" ? row[key] ? "Active" : "Inactive" : row[key] ?? "—"}</span> : key === "price" || key === "amount" ? money(row[key]) : key === "daily_calories" ? row[key] == null ? "—" : `${row[key]} kcal` : row[key] ?? "—"}</td>)}<td className="row-actions"><AdminActionButton action="edit" label={`Edit ${row.full_name || row.member_name || row.trainer_name || row.name || definition.title.slice(0, -1)}`} onClick={() => startEdit(row)} />{name === "members" && <AdminActionButton action="plan" label={`Manage ${row.full_name} membership plan`} onClick={() => openAssign(row)} />}{name === "memberDiets" && <AdminActionButton action="plan" label="Manage diet and workout plans" onClick={() => openMemberProgram({ member_id: row.member_id, full_name: row.member_name })} />}{name !== "memberProfiles" && <AdminActionButton action="delete" label={`Delete ${row.full_name || row.member_name || "record"}`} onClick={() => remove(row)} />}</td></tr>) : <tr><td colSpan={definition.columns.length + 1} className="empty-state">{query ? "No matching records." : "No records yet. Add the first one above."}</td></tr>}</tbody></table></div><AdminPagination count={rows.length} page={page} pageSize={pageSize} onPageChange={setPage} /></section>

    {editing && <div className="overlay" onMouseDown={e => { if (e.target === e.currentTarget) setEditing(null); }}><form className="edit-dialog" onSubmit={submit}><div className="dialog-title"><div><span className="section-kicker">RECORD DETAILS</span><h3>{editing[definition.id] ? "Edit record" : `Add ${definition.title.replace(/s$/, "")}`}</h3></div><button type="button" onClick={() => setEditing(null)}>×</button></div><div className="edit-grid">{definition.fields.map(([key, label, type, required, options]) => key === "meals" && name === "diets" ? <div className="diet-editor-field" key={key}><span>{label}</span><DietWeekEditor value={editing.meals} planId={editing.diet_plan_id} onChange={meals => setEditing(current => ({ ...current, meals }))} /><input type="hidden" name="meals" value={JSON.stringify(editing.meals)} /></div> : <label key={key}>{label}{type === "textarea" ? <textarea name={key} defaultValue={( ["meals", "weekly_schedule"].includes(key) ? JSON.stringify(editing[key] || planJsonTemplate(key), null, 2) : editing[key] ?? "")} required={required} rows={key === "meals" || key === "weekly_schedule" ? 8 : 3} /> : type === "select" ? <select name={key} defaultValue={editing[key] == null ? "" : String(editing[key])} required={required}><option value="">Select…</option>{options.map(option => <option key={option} value={option}>{option === "true" ? "Active" : option === "false" ? "Inactive" : option}</option>)}</select> : <input name={key} type={type} defaultValue={editing[key] ?? ""} required={required} min={key === "daily_calories" ? "1" : type === "number" ? "0" : undefined} max={key === "daily_calories" ? "10000" : undefined} step={key === "price" || key === "height_cm" || key === "body_weight_kg" ? "0.1" : type === "number" ? "1" : undefined} />}</label>)}</div>{error && <p className="form-error">{error}</p>}<div className="dialog-actions"><button type="button" className="button button-outline" onClick={() => setEditing(null)}>Cancel</button><button className="button button-primary" disabled={saving}>{saving ? "Saving…" : "Save record"}</button></div></form></div>}

    {assign && <div className="overlay" onMouseDown={e => { if (e.target === e.currentTarget) setAssign(null); }}><form className="edit-dialog assign-dialog" onSubmit={saveAssignment}><div className="dialog-title"><div><span className="section-kicker">MEMBERSHIP</span><h3>Assign a plan</h3><p>{assign.full_name}</p></div><button type="button" onClick={() => setAssign(null)}>×</button></div><label>Available plan<select required value={assignPlan} onChange={e => setAssignPlan(e.target.value)}><option value="">Choose a plan…</option>{plans.map(plan => <option value={plan.id} key={plan.id}>{plan.name} · {money(plan.price)} · {plan.duration_days} days</option>)}</select></label><div className="dialog-actions"><button type="button" className="button button-outline" onClick={() => setAssign(null)}>Cancel</button><button className="button button-primary">Assign plan</button></div></form></div>}



    {programMember && <div className="overlay" onMouseDown={e => { if (e.target === e.currentTarget) setProgramMember(null); }}><form className="edit-dialog assign-dialog" onSubmit={saveMemberProgram}><div className="dialog-title"><div><span className="section-kicker">MEMBER PLANS</span><h3>Manage diet and workout</h3><p>{programMember.full_name}</p></div><button type="button" onClick={() => setProgramMember(null)}>×</button></div>{programLoading ? <p className="empty-state">Loading member plans…</p> : programForm ? <><label>Diet plan<select required value={programForm.diet_plan_id} onChange={event => setProgramForm({ ...programForm, diet_plan_id: event.target.value })}><option value="">Choose a diet plan…</option>{dietOptions.map(item => <option key={item.diet_plan_id} value={item.diet_plan_id}>{item.plan_name}</option>)}</select></label><label>Workout plan<select required value={programForm.workout_plan_id} onChange={event => setProgramForm({ ...programForm, workout_plan_id: event.target.value })}><option value="">Choose a workout plan…</option>{programWorkoutOptions.map(item => <option key={item.workout_plan_id} value={item.workout_plan_id}>{item.title}</option>)}</select></label><label>Plan start date<input type="date" required value={programForm.start_date} onChange={event => setProgramForm({ ...programForm, start_date: event.target.value })} /></label><label>Diet notes<textarea rows={2} value={programForm.diet_notes} onChange={event => setProgramForm({ ...programForm, diet_notes: event.target.value })} /></label><label>Workout notes<textarea rows={2} value={programForm.workout_notes} onChange={event => setProgramForm({ ...programForm, workout_notes: event.target.value })} /></label>{(!dietOptions.length || !programWorkoutOptions.length) && <p className="form-error">Create at least one diet plan and one workout plan before assigning.</p>}{error && <p className="form-error">{error}</p>}</> : <>{error && <p className="form-error">{error}</p>}<p className="empty-state">Could not load the current plans.</p></>}<div className="dialog-actions"><button type="button" className="button button-outline" onClick={() => setProgramMember(null)}>Cancel</button><button className="button button-primary" disabled={programSaving || programLoading || !programForm || !dietOptions.length || !programWorkoutOptions.length}>{programSaving ? "Saving…" : "Save plans"}</button></div></form></div>}

  </div>;

}



function Reports() { const [tab, setTab] = useState("revenue"); const [rows, setRows] = useState([]); const [error, setError] = useState(""); const [page, setPage] = useState(1); useEffect(() => { api(`/reports/${tab}/`).then(data => setRows(rowsOf(data))).catch(e => setError(e.message)); }, [tab]); useEffect(() => setPage(1), [tab]); const columns = rows.length ? Object.keys(rows[0]) : []; const pageSize = 10; const visibleRows = rows.slice((page - 1) * pageSize, page * pageSize); return <div className="admin-content"><div className="resource-heading"><div><span className="section-kicker">INSIGHTS</span><h2>Reports</h2><p>Live reports generated from your database records.</p></div></div><div className="report-tabs">{[["revenue", "Monthly revenue"], ["members", "Member report"], ["attendance", "Attendance report"]].map(([key, label]) => <button key={key} className={tab === key ? "active" : ""} onClick={() => setTab(key)}>{label}</button>)}</div>{error && <p className="form-error">{error}</p>}<section className="panel data-panel"><div className="table-scroll"><table><thead><tr>{columns.map(col => <th key={col}>{col.replaceAll("_", " ")}</th>)}</tr></thead><tbody>{visibleRows.map((row, i) => <tr key={i}>{columns.map(col => <td key={col}>{row[col] ?? "—"}</td>)}</tr>)}</tbody></table>{!rows.length && !error && <div className="empty-state">No report data is available yet.</div>}</div><AdminPagination count={rows.length} page={page} pageSize={pageSize} onPageChange={setPage} /></section></div>; }



function ContactMessages() {

  const [messages, setMessages] = useState([]); const [query, setQuery] = useState(""); const [busy, setBusy] = useState(true); const [error, setError] = useState(""); const [notice, setNotice] = useState("");

  const load = useCallback(async () => { setBusy(true); setError(""); try { setMessages(rowsOf(await api("/contact-messages/"))); } catch (e) { setError(e.message); } finally { setBusy(false); } }, []);

  useEffect(() => { load(); }, [load]);

  async function setStatus(item, status) { try { await api(`/contact-messages/${item.id}/`, { method: "PATCH", body: JSON.stringify({ status }) }); setMessages(current => current.map(message => message.id === item.id ? { ...message, status } : message)); setNotice(`Message marked ${status.toLowerCase()}.`); } catch (e) { setError(e.message); } }

  async function remove(item) { if (!window.confirm(`Delete the message from ${item.name}?`)) return; try { await api(`/contact-messages/${item.id}/`, { method: "DELETE" }); setMessages(current => current.filter(message => message.id !== item.id)); setNotice("Contact message deleted."); } catch (e) { setError(e.message); } }

  const filtered = messages.filter(item => `${item.name} ${item.email} ${item.phone} ${item.subject} ${item.message}`.toLowerCase().includes(query.toLowerCase()));

  return <div className="admin-content"><div className="resource-heading"><div><span className="section-kicker">INBOX</span><h2>Contact Messages</h2><p>Read enquiries, update their status, or remove a message.</p></div><button className="button button-outline" onClick={load}>Refresh</button></div>{notice && <div className="notice-bar">{notice}<button onClick={() => setNotice("")}>×</button></div>}{error && <p className="form-error">{error}</p>}<section className="panel data-panel"><div className="table-toolbar"><input value={query} onChange={event => setQuery(event.target.value)} type="search" placeholder="Search name, subject, or message…"/><span>{filtered.length} messages</span></div><div className="contact-message-list">{busy ? <div className="empty-state">Loading contact messages…</div> : filtered.length ? filtered.map(item => <article className="contact-message-card" key={item.id}><div className="contact-message-heading"><div><span className={`message-status status-${item.status.toLowerCase()}`}>{item.status}</span><small>{new Date(item.created_at).toLocaleString()}</small></div><h3>{item.subject}</h3></div><p className="contact-message-body">{item.message}</p><div className="contact-message-sender"><b>{item.name}</b><a href={`mailto:${item.email}`}>{item.email}</a><a href={`tel:${item.phone.replace(/[^+\d]/g, "")}`}>{item.phone}</a></div><div className="contact-message-actions"><AdminActionButton action="read" label={`Mark ${item.name} message as read`} disabled={item.status === "Read"} onClick={() => setStatus(item, "Read")} /><AdminActionButton action="reply" label={`Mark ${item.name} message as replied`} disabled={item.status === "Replied"} onClick={() => setStatus(item, "Replied")} /><AdminActionButton action="delete" label={`Delete message from ${item.name}`} onClick={() => remove(item)} /></div></article>) : <div className="empty-state">{query ? "No matching messages." : "No contact messages yet."}</div>}</div></section></div>;

}



function MemberDashboard({ navigate }) {

  const [profile, setProfile] = useState(null); const [attendance, setAttendance] = useState([]); const [payments, setPayments] = useState([]); const [workouts, setWorkouts] = useState([]); const [error, setError] = useState("");

  const load = useCallback(async () => { try { const result = await Promise.all([api("/member/me/"), api("/member/attendance/"), api("/member/payments/"), api("/member/workouts/")]); setProfile(result[0]); setAttendance(rowsOf(result[1])); setPayments(rowsOf(result[2])); setWorkouts(rowsOf(result[3])); } catch (e) { setError(e.message); } }, []);

  useEffect(() => { load(); }, [load]);

  async function signOut() { await logout(); navigate("/login/member", true); }

  const user = getTokens().user;

  return <div className="member-app"><header className="member-top"><Link to="/" navigate={navigate} className="brand"><span className="brand-mark">f</span><span><b>FITCORE</b><small>MEMBER SPACE</small></span></Link><div><span>Hi, {profile?.full_name || user?.username}</span><button className="button button-outline" onClick={signOut}>Log out</button></div></header><main className="member-content"><div className="member-welcome"><span className="section-kicker">YOUR MEMBER DASHBOARD</span><h1>Welcome back, {profile?.full_name?.split(" ")[0] || "there"}.</h1><p>Your FitCore membership and training, together in one place.</p></div>{error && <p className="form-error">{error}</p>}<div className="member-summary"><article><small>MEMBERSHIP</small><strong>{profile?.membership_type || "No plan assigned"}</strong><span>{profile?.membership_end ? `Expires ${profile.membership_end}` : "Ask the front desk about plans"}</span></article><article><small>MEMBER STATUS</small><strong>{profile?.status || "—"}</strong><span>Joined {profile?.join_date || "—"}</span></article><article><small>TRAINING PLANS</small><strong>{workouts.length}</strong><span>Plans assigned to you</span></article></div><div className="member-sections"><section className="panel"><div className="panel-heading"><div><h2>Your workout plan</h2><p>Plans your trainer assigned to you</p></div></div>{workouts.length ? workouts.map(plan => <article className="workout-card" key={plan.workout_plan_id}><span className="badge">{plan.difficulty_level || "Training"}</span><h3>{plan.title}</h3><p>{plan.goal}</p><small>Coach: {plan.trainer_name || "FitCore trainer"}</small>{plan.description && <p>{plan.description}</p>}</article>) : <p className="empty-state">Your trainer has not assigned a workout yet.</p>}</section><section className="panel"><div className="panel-heading"><div><h2>Attendance history</h2><p>Your recorded gym visits</p></div></div><SimpleTable rows={attendance} columns={[["visit_date", "Date"], ["in_time", "Check in"], ["out_time", "Check out"], ["status", "Status"]]} /></section><section className="panel"><div className="panel-heading"><div><h2>Payment history</h2><p>Your recorded payments</p></div></div><SimpleTable rows={payments} columns={[["payment_date", "Date"], ["amount", "Amount"], ["method", "Method"], ["status", "Status"]]} /></section></div></main></div>;

}



function SimpleTable({ rows, columns }) { return rows.length ? <div className="table-scroll"><table><thead><tr>{columns.map(([, label]) => <th key={label}>{label}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={index}>{columns.map(([key]) => <td key={key}>{key === "amount" ? money(row[key]) : row[key] ?? "—"}</td>)}</tr>)}</tbody></table></div> : <p className="empty-state">No records to show yet.</p>; }



export default function App() {

  const [location, navigate] = usePath();

  const [theme, setTheme] = useState(() => {

    const saved = window.localStorage.getItem("fitcore_theme");

    return saved === "dark" || saved === "light" ? saved : window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";

  });

  const [path, query = ""] = location.split("?");

  const session = getTokens();

  const protectedPath = path === "/admin" || path === "/member";

  useEffect(() => {

    if (!protectedPath) return;

    if (!session.access) { navigate(path === "/admin" ? "/login/admin" : "/login/member", true); return; }

    if (path === "/admin" && session.user?.role !== "admin") navigate("/login/admin", true);

    if (path === "/member" && session.user?.role !== "member") navigate("/login/member", true);

  }, [location]);

  useEffect(() => { document.title = path === "/" ? "FitCore | Gym Management" : `FitCore | ${path.split("/").filter(Boolean).join(" ").replace(/\b\w/g, c => c.toUpperCase())}`; }, [path]);

  useEffect(() => {

    document.documentElement.dataset.theme = theme;

    window.localStorage.setItem("fitcore_theme", theme);

    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#17131e" : "#f6f1ff");

  }, [theme]);

  let page = <HomePage navigate={navigate} />;

  if (path === "/about") page = <AboutPage navigate={navigate} />;

  else if (path === "/features") page = <FeaturesPage navigate={navigate} />;

  else if (path === "/equipment" || path.startsWith("/equipment/")) page = <SiteLayout navigate={navigate} active="/equipment"><EquipmentPage navigate={navigate} slug={path.split("/")[2] || ""} /></SiteLayout>;

  else if (path === "/contact") page = <ContactPage navigate={navigate} />;

  else if (path === "/demo") page = <DemoPage navigate={navigate} />;

  else if (path === "/login/admin") page = <AuthPage navigate={navigate} role="admin" />;

  else if (path === "/login/member") page = <AuthPage navigate={navigate} role="member" />;

  else if (path === "/register") page = <AuthPage navigate={navigate} role="member" mode="register" />;

  else if (path === "/password-reset") page = <AuthPage navigate={navigate} role="member" mode="reset" />;

  else if (path === "/reset-password") page = <AuthPage navigate={navigate} role="member" mode="confirm" query={query} />;

  else if (path === "/admin") page = session.user?.role === "admin" ? <AdminDashboard navigate={navigate} /> : null;

  else if (path === "/member") page = session.user?.role === "member" ? <MemberWorkspace navigate={navigate} /> : null;

  return <>{page}<button className="theme-toggle" type="button" onClick={() => setTheme(current => current === "dark" ? "light" : "dark")} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`} title={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}><span aria-hidden="true">{theme === "dark" ? "☀" : "☾"}</span><b>{theme === "dark" ? "Light" : "Dark"}</b></button></>;

}

