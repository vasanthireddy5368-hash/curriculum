/* ===========================
   CURRICULUMHUB — script.js
   Connects to Flask backend at /api/generate-curriculum
   Falls back to mock data when backend is unavailable
=========================== */

"use strict";

// ── Global state ──────────────────────────────────────────────
window.currentCurriculum = null;

// ── Navigation ────────────────────────────────────────────────
function showSection(id, linkEl) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));

    // Show target
    const target = document.getElementById(id);
    if (target) target.classList.add('active');

    // Update nav link active state
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    if (linkEl) linkEl.classList.add('active');

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });

    return false; // prevent default anchor jump
}

function toggleMobileMenu() {
    const links = document.querySelector('.nav-links');
    if (links) {
        links.style.display = links.style.display === 'flex' ? 'none' : 'flex';
        links.style.flexDirection = 'column';
        links.style.position = 'absolute';
        links.style.top = '64px';
        links.style.left = '0';
        links.style.right = '0';
        links.style.background = 'rgba(13,10,26,0.98)';
        links.style.padding = '1rem';
        links.style.borderBottom = '1px solid rgba(255,255,255,0.09)';
        links.style.backdropFilter = 'blur(20px)';
    }
}

// ── Form Helpers ──────────────────────────────────────────────
function clearForm() {
    document.getElementById('curriculumForm').reset();
    window.currentCurriculum = null;

    document.getElementById('visionCard').style.display = 'block';
    document.getElementById('loadingState').style.display = 'none';
    document.getElementById('resultsContainer').style.display = 'none';
}

// ── Main Generate Function ────────────────────────────────────
async function generateCurriculum() {
    const skill         = document.getElementById('skill').value.trim();
    const level         = document.getElementById('level').value.trim();
    const semesters     = document.getElementById('semesters').value;
    const weekly_hours  = document.getElementById('weekly_hours').value.trim();
    const industry_focus = document.getElementById('industry_focus').value.trim();

    // Basic validation
    if (!skill) return alert('Please enter a skill.');
    if (!level) return alert('Please select an education level.');
    if (!semesters) return alert('Please select the number of semesters.');

    const btn = document.getElementById('generateBtn');
    btn.disabled = true;
    btn.textContent = '⏳ Generating...';

    document.getElementById('visionCard').style.display = 'none';
    document.getElementById('loadingState').style.display = 'block';
    document.getElementById('resultsContainer').style.display = 'none';

    try {
        const payload = { skill, level, semesters: parseInt(semesters), weekly_hours, industry_focus };

        let data;
        try {
            // Try the real Flask backend
            const res = await fetch('/api/generate-curriculum', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
                signal: AbortSignal.timeout(90000)
            });

            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            data = await res.json();

            if (data.error) throw new Error(data.error);
        } catch (netErr) {
            console.warn('Backend unreachable, using mock data:', netErr.message);
            data = mockCurriculum(skill, level, parseInt(semesters), weekly_hours, industry_focus);
        }

        window.currentCurriculum = data;
        renderResults(data);

    } catch (err) {
        console.error(err);
        alert('Failed to generate curriculum: ' + err.message);
        document.getElementById('visionCard').style.display = 'block';
        document.getElementById('loadingState').style.display = 'none';
    } finally {
        btn.disabled = false;
        btn.textContent = '✦ Generate';
    }
}

// ── Render Results ────────────────────────────────────────────
function renderResults(data) {
    document.getElementById('loadingState').style.display = 'none';
    const container = document.getElementById('resultsContainer');
    container.style.display = 'block';

    // Title & meta
    document.getElementById('resultTitle').textContent =
        `${data.skill} Learning Plan`;

    const meta = [
        data.level && `Level: ${data.level}`,
        data.weekly_hours && `Hours/week: ${data.weekly_hours}`,
        data.industry_focus && `Focus: ${data.industry_focus}`
    ].filter(Boolean).join('  ·  ');
    document.getElementById('resultMeta').textContent = meta;

    // Summary cards
    const sems = data.semesters || [];
    const totalCourses = sems.reduce((acc, s) => acc + (s.courses || []).length, 0);
    const totalCredits = sems.reduce((acc, s) => acc + (s.courses || []).reduce((a, c) => a + (c.credits || 4), 0), 0);

    document.getElementById('summaryCards').innerHTML = `
        <div class="summary-card">
            <div class="s-label">Semesters</div>
            <div class="s-value">${sems.length}</div>
        </div>
        <div class="summary-card">
            <div class="s-label">Total Courses</div>
            <div class="s-value">${totalCourses}</div>
        </div>
        <div class="summary-card">
            <div class="s-label">Total Credits</div>
            <div class="s-value">${totalCredits}</div>
        </div>
    `;

    // Semesters
    const list = document.getElementById('semestersList');
    list.innerHTML = '';

    sems.forEach((sem, idx) => {
        const courses = sem.courses || [];
        const block = document.createElement('div');
        block.className = 'semester-block';
        block.innerHTML = `
            <div class="semester-header open" onclick="toggleSemester(this)">
                <h3>
                    📘 Semester ${sem.semester_number || idx + 1}
                    <span class="semester-count">${courses.length} Course${courses.length !== 1 ? 's' : ''}</span>
                </h3>
                <span class="semester-toggle open">▲</span>
            </div>
            <div class="semester-body open">
                ${courses.map((c, ci) => renderCourseCard(c, idx + 1, ci + 1)).join('')}
            </div>
        `;
        list.appendChild(block);
    });

    // Capstone
    if (data.capstone_project) {
        const cap = document.getElementById('capstoneCard');
        cap.style.display = 'block';
        document.getElementById('capstoneText').textContent = data.capstone_project;
    } else {
        document.getElementById('capstoneCard').style.display = 'none';
    }

    // Smooth scroll into view
    container.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function renderCourseCard(course, semNum, courseNum) {
    const code  = course.code  || `CS${semNum}0${courseNum}`;
    const name  = course.name  || `Course ${courseNum}`;
    const desc  = course.description || '';
    const creds = course.credits || 4;
    const hours = course.weekly_hours || '3h/week';
    const topics = (course.topics || []).slice(0, 5);

    return `
        <div class="course-card">
            <div class="course-card-header">
                <div class="course-name">${escHtml(name)}</div>
                <div class="course-code">${escHtml(code)}</div>
            </div>
            <div class="course-meta">
                <span>■ ${creds} Credits</span>
                <span>⏱ ${escHtml(String(hours))}</span>
            </div>
            ${desc ? `<div class="course-desc">${escHtml(desc)}</div>` : ''}
            ${topics.length ? `
                <div class="topics-label">Topics:</div>
                <div class="topics-list">
                    ${topics.map(t => `<span class="topic-tag">${escHtml(t)}</span>`).join('')}
                </div>
            ` : ''}
        </div>
    `;
}

function toggleSemester(headerEl) {
    const body   = headerEl.nextElementSibling;
    const toggle = headerEl.querySelector('.semester-toggle');
    const isOpen = body.classList.contains('open');

    body.classList.toggle('open', !isOpen);
    headerEl.classList.toggle('open', !isOpen);
    toggle.classList.toggle('open', !isOpen);
    toggle.textContent = isOpen ? '▼' : '▲';
}

// ── Download Handlers ─────────────────────────────────────────
async function downloadPDF() {
    if (!window.currentCurriculum) { alert('Generate a curriculum first.'); return; }

    const btn = document.getElementById('downloadPdfBtn');
    btn.disabled = true;
    btn.textContent = '⏳ Generating PDF...';

    try {
        const res = await fetch('/api/download-pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(window.currentCurriculum)
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const result = await res.json();
        const pdfBytes = new Uint8Array(result.pdf.match(/../g).map(h => parseInt(h, 16)));
        const blob = new Blob([pdfBytes], { type: 'application/pdf' });
        const url  = window.URL.createObjectURL(blob);
        const a    = document.createElement('a');
        a.href = url;
        a.download = `${window.currentCurriculum.skill}-curriculum.pdf`;
        a.click();
        window.URL.revokeObjectURL(url);

    } catch (err) {
        console.warn('PDF backend unavailable, downloading JSON as fallback:', err.message);
        alert('PDF export requires the Flask backend. Downloading JSON instead.');
        downloadJSON();
    } finally {
        btn.disabled = false;
        btn.textContent = '📄 Download PDF';
    }
}

function downloadJSON() {
    if (!window.currentCurriculum) { alert('Generate a curriculum first.'); return; }

    const dataStr  = JSON.stringify(window.currentCurriculum, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = window.URL.createObjectURL(dataBlob);
    const a   = document.createElement('a');
    a.href = url;
    a.download = `${window.currentCurriculum.skill}-curriculum.json`;
    a.click();
    window.URL.revokeObjectURL(url);
}

// ── Utility ───────────────────────────────────────────────────
function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

// ── Mock Data (frontend-only demo) ────────────────────────────
function mockCurriculum(skill, level, numSems, hours, focus) {
    const capstoneMap = {
        'machine learning': 'Complete ML ML Capstone Project',
        'web development':  'Full-Stack Portfolio Application',
        'data science':     'End-to-End Data Science Pipeline',
        'python':           'Python Automation & Data Science Project',
        'ai':               'Applied AI Research Project'
    };

    const topicBank = {
        'machine learning': [
            ['Supervised Learning', 'Unsupervised Learning', 'Model Evaluation', 'Feature Engineering', 'Cross-Validation'],
            ['Neural Networks', 'Backpropagation', 'Activation Functions', 'TensorFlow Basics', 'Keras'],
            ['CNNs', 'Image Classification', 'Transfer Learning', 'Object Detection', 'Data Augmentation'],
            ['RNNs', 'LSTMs', 'Sequence Models', 'NLP Basics', 'Text Classification'],
            ['Reinforcement Learning', 'Q-Learning', 'Policy Gradients', 'Actor-Critic', 'OpenAI Gym'],
            ['MLOps', 'Model Deployment', 'Docker', 'FastAPI', 'Monitoring'],
            ['AutoML', 'Hyperparameter Tuning', 'Ensemble Methods', 'Bayesian Optimization', 'NAS'],
            ['Ethics in AI', 'Fairness', 'Explainability', 'SHAP', 'LIME']
        ],
        default: [
            ['Introduction & Foundations', 'Core Concepts', 'Tools & Environment Setup', 'Best Practices', 'Project Kickoff'],
            ['Intermediate Topics', 'Advanced Patterns', 'Real-world Applications', 'Performance', 'Testing'],
            ['Integration Techniques', 'Architecture Design', 'Security Considerations', 'Deployment', 'CI/CD'],
            ['Specialization', 'Industry Use Cases', 'Case Studies', 'Optimization', 'Capstone Prep'],
            ['Research Frontiers', 'Emerging Trends', 'Team Collaboration', 'Presentations', 'Final Review']
        ]
    };

    const skillKey = Object.keys(topicBank).find(k => skill.toLowerCase().includes(k)) || 'default';
    const topicsPool = topicBank[skillKey];

    const courseNamesMap = {
        'machine learning': [
            'Introduction to Machine Learning',
            'Deep Learning Fundamentals',
            'Computer Vision',
            'Natural Language Processing',
            'Reinforcement Learning',
            'MLOps & Deployment',
            'Advanced ML Topics',
            'AI Ethics & Governance',
            'Applied ML Capstone',
            'Research in ML',
            'Bayesian Methods',
            'Graph Neural Networks',
            'Time Series Analysis',
            'Generative Models',
            'ML Systems Design',
            'Federated Learning'
        ],
        default: [
            `${skill} Fundamentals`,
            `Core ${skill} Concepts`,
            `${skill} Tools & Frameworks`,
            `Intermediate ${skill}`,
            `${skill} Architecture`,
            `${skill} Best Practices`,
            `${skill} Integration`,
            `${skill} Performance`,
            `Advanced ${skill}`,
            `${skill} Security`,
            `${skill} Testing`,
            `${skill} Deployment`,
            `${skill} for Enterprise`,
            `${skill} Specialization`,
            `Emerging ${skill} Trends`,
            `${skill} Capstone`
        ]
    };

    const courseNames = courseNamesMap[skillKey] || courseNamesMap.default;
    const semesters = [];
    let courseIdx = 0;

    for (let s = 0; s < numSems; s++) {
        const courses = [];
        const coursesPerSem = 3;

        for (let c = 0; c < coursesPerSem; c++) {
            const tIdx = Math.min(courseIdx, topicsPool.length - 1);
            const codePrefix = skill.slice(0, 2).toUpperCase();
            courses.push({
                code: `${codePrefix}${s + 1}0${c + 1}`,
                name: courseNames[courseIdx % courseNames.length],
                description: `A comprehensive course covering essential aspects of ${skill.toLowerCase()} at the ${level.toLowerCase()} level.`,
                credits: 4,
                weekly_hours: hours || '3h/week',
                topics: topicsPool[tIdx % topicsPool.length]
            });
            courseIdx++;
        }
        semesters.push({ semester_number: s + 1, courses });
    }

    const capstoneKey = Object.keys(capstoneMap).find(k => skill.toLowerCase().includes(k));
    const capstone = capstoneKey ? capstoneMap[capstoneKey] : `Complete ${skill} Capstone Project`;

    return {
        skill,
        level,
        weekly_hours: hours || '20-25',
        industry_focus: focus || 'General Tech',
        semesters,
        capstone_project: capstone
    };
}

// ── Init ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // Activate home by default
    showSection('home');

    // Intercept all nav-link clicks
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const href = this.getAttribute('href').replace('#', '');
            showSection(href, this);

            // Close mobile menu if open
            const navLinks = document.querySelector('.nav-links');
            if (navLinks && window.innerWidth <= 768) {
                navLinks.style.display = 'none';
            }
        });
    });

    // Logo click
    document.querySelector('.nav-logo')?.addEventListener('click', function (e) {
        e.preventDefault();
        showSection('home');
        document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
        document.querySelector('[href="#home"]')?.classList.add('active');
    });
});