// Browser runtime configuration. Set this to the deployed Django API root.
window.APP_CONFIG = window.APP_CONFIG || {
  API_BASE_URL: "",
  DEMO_VIDEO_URL: "/assets/fitcore-product-walkthrough.webm",
  CONTACT_EMAIL: "anujphadtare82@gmail.com",
  CONTACT_PHONE: "9834825864",
  CONTACT_ADDRESS: "Navi Mumbai",
  CONTACT_HOURS: "",
  SAMPLE_MEMBERSHIP_PLANS: [
    { name: "Basic", duration_days: 30, price: 999, description: "A flexible monthly membership to build a consistent gym routine." },
    { name: "Premium", duration_days: 30, price: 1999, description: "More coaching and class access to keep your progress moving." },
    { name: "Annual", duration_days: 365, price: 8999, description: "A full year of training with our best long-term value." },
    { name: "Performance", duration_days: 30, price: 2499, description: "Focused coaching and a personalized approach to performance." }
  ]
};
