USE buildforge;

INSERT INTO users (id, email, password_hash) VALUES
(1, 'anya@buildforge.dev', 'pbkdf2:sha256:1000000$buildforge$27b1d8b79cf85ff69b797ffc62554965376c677e392b4c7749a688c5c5d91147'),
(2, 'rohan@buildforge.dev', 'pbkdf2:sha256:1000000$buildforge$27b1d8b79cf85ff69b797ffc62554965376c677e392b4c7749a688c5c5d91147'),
(3, 'maya@buildforge.dev', 'pbkdf2:sha256:1000000$buildforge$27b1d8b79cf85ff69b797ffc62554965376c677e392b4c7749a688c5c5d91147')
ON DUPLICATE KEY UPDATE email = VALUES(email);

INSERT INTO profiles (user_id, name, email, tech_stack, interests, experience_level, availability, github_link, linkedin_link) VALUES
(1, 'Anya Shah', 'anya@buildforge.dev', 'React, Flask, MySQL', 'Web, Open Source, AI', 'Intermediate', '10 hrs/week', 'https://github.com/anya', 'https://linkedin.com/in/anya'),
(2, 'Rohan Mehta', 'rohan@buildforge.dev', 'Python, TensorFlow, FastAPI', 'AI, Data', 'Advanced', 'Weekends', 'https://github.com/rohan', 'https://linkedin.com/in/rohan'),
(3, 'Maya Iyer', 'maya@buildforge.dev', 'React, Node, Design Systems', 'Web, Developer Tools', 'Intermediate', 'Flexible', 'https://github.com/maya', 'https://linkedin.com/in/maya')
ON DUPLICATE KEY UPDATE name = VALUES(name), tech_stack = VALUES(tech_stack), interests = VALUES(interests);

INSERT INTO skills (id, name) VALUES
(1, 'React'), (2, 'Flask'), (3, 'MySQL'), (4, 'Python'), (5, 'TensorFlow'),
(6, 'FastAPI'), (7, 'Node'), (8, 'UI Design'), (9, 'Docker'), (10, 'TypeScript')
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT IGNORE INTO user_skills (user_id, skill_id) VALUES
(1, 1), (1, 2), (1, 3), (1, 4),
(2, 4), (2, 5), (2, 6), (2, 9),
(3, 1), (3, 7), (3, 8), (3, 10);

INSERT INTO projects (id, owner_id, title, description, domain, required_roles, duration, difficulty, status) VALUES
(1, 1, 'Campus Carbon Tracker', 'A dashboard that helps college clubs measure event emissions and publish greener alternatives.', 'Web', 'Frontend engineer, Data API builder', '6 weeks', 'Intermediate', 'Recruiting'),
(2, 2, 'Study Buddy Recommender', 'A lightweight matching engine for peer study groups using skills, courses, and availability.', 'AI', 'ML engineer, React developer', '8 weeks', 'Intermediate', 'Recruiting'),
(3, 3, 'Open Source Issue Navigator', 'A curated board for beginner-friendly issues across student-friendly repositories.', 'Developer Tools', 'Full-stack developer', '4 weeks', 'Beginner', 'Ongoing')
ON DUPLICATE KEY UPDATE title = VALUES(title), status = VALUES(status);

INSERT IGNORE INTO project_required_skills (project_id, skill_id) VALUES
(1, 1), (1, 2), (1, 3),
(2, 1), (2, 4), (2, 5),
(3, 1), (3, 7), (3, 10);

INSERT INTO applications (project_id, applicant_id, status, message) VALUES
(1, 3, 'Pending', 'I can own the interface and component system.'),
(2, 1, 'Accepted', 'I can build the React dashboard and Flask endpoints.')
ON DUPLICATE KEY UPDATE status = VALUES(status), message = VALUES(message);

INSERT INTO open_source_opportunities (id, repository_name, issue_title, tech_stack, difficulty, good_first_issue, link) VALUES
(1, 'react-hook-form/react-hook-form', 'Improve examples for form validation states', 'React, TypeScript', 'Beginner', TRUE, 'https://github.com/react-hook-form/react-hook-form/issues'),
(2, 'pallets/flask', 'Add documentation example for app factories', 'Python, Flask', 'Beginner', TRUE, 'https://github.com/pallets/flask/issues'),
(3, 'mysql/mysql-server', 'Improve setup docs for sample databases', 'MySQL, Docker', 'Intermediate', TRUE, 'https://github.com/mysql/mysql-server/issues'),
(4, 'fastapi/fastapi', 'Clarify dependency injection tutorial', 'Python, FastAPI', 'Beginner', TRUE, 'https://github.com/fastapi/fastapi/issues'),
(5, 'tensorflow/tensorflow', 'Add beginner test coverage for dataset utility', 'Python, TensorFlow', 'Advanced', FALSE, 'https://github.com/tensorflow/tensorflow/issues')
ON DUPLICATE KEY UPDATE issue_title = VALUES(issue_title), tech_stack = VALUES(tech_stack);
