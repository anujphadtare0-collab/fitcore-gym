const express = require("express");
const cors = require("cors");
const path = require("path");
const db = require("./db");
require("dotenv").config();

const app = express();
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, "../public")));

const resources = {
  members: {
    table: "members", key: "member_id",
    fields: ["full_name", "email", "phone", "gender", "join_date", "membership_type", "membership_end", "status"]
  },
  trainers: {
    table: "trainers", key: "trainer_id",
    fields: ["trainer_name", "email", "phone", "specialization", "experience", "status"]
  },
  workouts: {
    table: "workout_plans", key: "workout_plan_id",
    fields: ["trainer_id", "title", "goal", "difficulty_level", "description"]
  },
  attendance: {
    table: "attendance", key: "attendance_id",
    fields: ["member_id", "visit_date", "in_time", "out_time", "status"]
  },
  diets: {
    table: "diet_plans", key: "diet_plan_id",
    fields: ["plan_name", "goal", "daily_calories", "description"]
  },
  memberDiets: {
    table: "member_diet", key: "member_diet_id",
    fields: ["member_id", "diet_plan_id", "start_date", "notes"]
  },
  equipment: {
    table: "equipment", key: "equipment_id",
    fields: ["equipment_name", "category", "purchase_date", "last_maintenance_date", "condition_status", "notes"]
  },
  schedules: {
    table: "trainer_schedule", key: "schedule_id",
    fields: ["trainer_id", "schedule_date", "start_time", "end_time", "activity"]
  }
};

app.get("/api/health", async (req, res) => {
  try {
    await db.query("SELECT 1");
    res.json({ status: "ok", database: "connected" });
  } catch (error) {
    res.status(500).json({ status: "error", message: "Database connection failed" });
  }
});

app.get("/api/dashboard", async (req, res) => {
  try {
    const [[members]] = await db.query("SELECT COUNT(*) AS total FROM members");
    const [[trainers]] = await db.query("SELECT COUNT(*) AS total FROM trainers");
    const [[present]] = await db.query(
      "SELECT COUNT(*) AS total FROM attendance WHERE visit_date = CURDATE() AND status = 'Present'"
    );
    const [[equipment]] = await db.query(
      "SELECT COUNT(*) AS total FROM equipment WHERE LOWER(condition_status) IN ('operational','working')"
    );
    const [recent] = await db.query(`
      SELECT a.attendance_id, m.full_name, a.visit_date, a.in_time, a.out_time, a.status
      FROM attendance a JOIN members m ON m.member_id = a.member_id
      ORDER BY a.visit_date DESC, a.attendance_id DESC LIMIT 6
    `);
    res.json({
      totalMembers: members.total,
      totalTrainers: trainers.total,
      todayAttendance: present.total,
      operationalEquipment: equipment.total,
      recentAttendance: recent
    });
  } catch (error) {
    res.status(500).json({ error: "Could not load dashboard. Check that your database tables match database.sql." });
  }
});

for (const [route, config] of Object.entries(resources)) {
  app.get(`/api/${route}`, async (req, res) => {
    try {
      const [rows] = await db.query(`SELECT * FROM ${config.table} ORDER BY ${config.key} DESC`);
      res.json(rows);
    } catch (error) {
      res.status(500).json({ error: `Could not fetch ${route}` });
    }
  });

  app.post(`/api/${route}`, async (req, res) => {
    try {
      const fields = config.fields.filter(field => req.body[field] !== undefined);
      if (!fields.length) return res.status(400).json({ error: "Please provide at least one valid field." });
      const values = fields.map(field => req.body[field] === "" ? null : req.body[field]);
      const placeholders = fields.map(() => "?").join(", ");
      const [result] = await db.query(
        `INSERT INTO ${config.table} (${fields.join(", ")}) VALUES (${placeholders})`, values
      );
      res.status(201).json({ message: "Record created", id: result.insertId });
    } catch (error) {
      res.status(400).json({ error: error.code === "ER_DUP_ENTRY" ? "This email already exists." : "Could not create record. Check required fields and foreign keys." });
    }
  });

  app.put(`/api/${route}/:id`, async (req, res) => {
    try {
      const fields = config.fields.filter(field => req.body[field] !== undefined);
      if (!fields.length) return res.status(400).json({ error: "No valid fields to update." });
      const values = fields.map(field => req.body[field] === "" ? null : req.body[field]);
      values.push(req.params.id);
      const [result] = await db.query(
        `UPDATE ${config.table} SET ${fields.map(field => `${field} = ?`).join(", ")} WHERE ${config.key} = ?`, values
      );
      if (!result.affectedRows) return res.status(404).json({ error: "Record not found." });
      res.json({ message: "Record updated" });
    } catch (error) {
      res.status(400).json({ error: "Could not update record. Check the supplied values." });
    }
  });

  app.delete(`/api/${route}/:id`, async (req, res) => {
    try {
      const [result] = await db.query(
        `DELETE FROM ${config.table} WHERE ${config.key} = ?`, [req.params.id]
      );
      if (!result.affectedRows) return res.status(404).json({ error: "Record not found." });
      res.json({ message: "Record deleted" });
    } catch (error) {
      res.status(400).json({ error: "Could not delete record. It may be linked to another record." });
    }
  });
}

app.get("/api/member-options", async (req, res) => {
  try {
    const [rows] = await db.query("SELECT member_id, full_name FROM members ORDER BY full_name");
    res.json(rows);
  } catch { res.status(500).json({ error: "Could not load members" }); }
});
app.get("/api/trainer-options", async (req, res) => {
  try {
    const [rows] = await db.query("SELECT trainer_id, trainer_name FROM trainers ORDER BY trainer_name");
    res.json(rows);
  } catch { res.status(500).json({ error: "Could not load trainers" }); }
});

app.use("/api", (req, res) => res.status(404).json({ error: "API endpoint not found" }));

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => console.log(`Gym Management System running at http://localhost:${PORT}`));
