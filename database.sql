CREATE DATABASE IF NOT EXISTS gym_management;
USE gym_management;

CREATE TABLE IF NOT EXISTS members (
  member_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(120) UNIQUE,
  phone VARCHAR(20),
  gender VARCHAR(20),
  join_date DATE,
  membership_type VARCHAR(40),
  membership_end DATE,
  status VARCHAR(20) DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS trainers (
  trainer_id INT AUTO_INCREMENT PRIMARY KEY,
  trainer_name VARCHAR(100) NOT NULL,
  email VARCHAR(120) UNIQUE,
  phone VARCHAR(20),
  specialization VARCHAR(100),
  experience INT DEFAULT 0,
  status VARCHAR(20) DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS workout_plans (
  workout_plan_id INT AUTO_INCREMENT PRIMARY KEY,
  trainer_id INT,
  title VARCHAR(100) NOT NULL,
  goal VARCHAR(100),
  difficulty_level VARCHAR(30),
  description TEXT,
  FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS attendance (
  attendance_id INT AUTO_INCREMENT PRIMARY KEY,
  member_id INT NOT NULL,
  visit_date DATE NOT NULL,
  in_time TIME,
  out_time TIME,
  status VARCHAR(30) DEFAULT 'Present',
  FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS diet_plans (
  diet_plan_id INT AUTO_INCREMENT PRIMARY KEY,
  plan_name VARCHAR(100) NOT NULL,
  goal VARCHAR(100),
  daily_calories INT,
  description TEXT
);

CREATE TABLE IF NOT EXISTS member_diet (
  member_diet_id INT AUTO_INCREMENT PRIMARY KEY,
  member_id INT NOT NULL,
  diet_plan_id INT NOT NULL,
  start_date DATE,
  notes TEXT,
  FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE,
  FOREIGN KEY (diet_plan_id) REFERENCES diet_plans(diet_plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS equipment (
  equipment_id INT AUTO_INCREMENT PRIMARY KEY,
  equipment_name VARCHAR(100) NOT NULL,
  category VARCHAR(40),
  purchase_date DATE,
  last_maintenance_date DATE,
  condition_status VARCHAR(30) DEFAULT 'operational',
  notes TEXT
);

CREATE TABLE IF NOT EXISTS trainer_schedule (
  schedule_id INT AUTO_INCREMENT PRIMARY KEY,
  trainer_id INT NOT NULL,
  schedule_date DATE NOT NULL,
  start_time TIME,
  end_time TIME,
  activity VARCHAR(100),
  FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE CASCADE
);
