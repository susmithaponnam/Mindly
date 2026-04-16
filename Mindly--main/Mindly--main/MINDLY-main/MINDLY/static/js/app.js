// Core Logic for Mindly 3D UI
let isSignupMode = false;

// DOM Elements
const flipper = document.getElementById('flipper');
const authContainer = document.querySelector('.flip-container');
const authView = document.getElementById('auth-view');
const publicView = document.getElementById('public-view');
const mainView = document.getElementById('main-view');

const loginForm = document.getElementById('login-form');
const signupForm = document.getElementById('signup-form');
const logoutBtn = document.getElementById('logout-btn');

// State
let currentMonth = new Date().getMonth(); // 0-11
let currentYear = new Date().getFullYear();
let selectedDateStr = "";
let currentHabits = [];
let habitLogs = [];
let assessmentConfig = null;
let journalMoodChart = null;
let currentJournalEntry = null;
let removedJournalImageSlots = new Set();

// --- Visual Toggles ---
function toggleCard() {
    isSignupMode = !isSignupMode;
    if (isSignupMode) authContainer.classList.add('hover');
    else authContainer.classList.remove('hover');
}

function showAuth() {
    publicView.classList.remove('hidden');
    mainView.classList.add('hidden');
}

function showDashboard() {
    publicView.classList.add('hidden');
    mainView.classList.remove('hidden');
    applyTheme(localStorage.getItem('mindly-theme') || 'dark');
    switchView('dashboard');
}

function focusAuth(mode = 'login') {
    if (mode === 'signup' && !isSignupMode) {
        toggleCard();
    } else if (mode === 'login' && isSignupMode) {
        toggleCard();
    }
    authView.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function toggleSidebar() {
    const sb = document.getElementById('sidebar');
    if (sb.classList.contains('sidebar-closed')) {
        sb.classList.remove('sidebar-closed');
        sb.classList.add('sidebar-open');
    } else {
        sb.classList.remove('sidebar-open');
        sb.classList.add('sidebar-closed');
    }
}

function switchView(viewId) {
    document.querySelectorAll('.view-section').forEach(el => el.classList.remove('active'));
    document.getElementById('view-' + viewId).classList.add('active');
    
    // update nav styling
    document.querySelectorAll('.nav-link').forEach(el => {
        el.classList.remove('bg-white/5', 'border', 'border-white/10', 'text-white');
        el.classList.add('text-gray-400');
    });
    
    // trigger individual loaders
    if(viewId === 'dashboard') fetchDashboardData();
    if(viewId === 'assessment') loadAssessmentOptions();
    if(viewId === 'journal') initCalendar();
    if(viewId === 'habits') loadHabits();
    if(viewId === 'reminders') loadReminders();
    if(viewId === 'profile') loadProfile();
    if(viewId === 'recommendations') loadRecommendations();
    if(viewId === 'booking') loadBookingProfile();
    if(viewId === 'contact') {
        document.getElementById('contact-feedback').classList.add('hidden');
        document.getElementById('contact-form').reset();
    }
    
    if(window.innerWidth < 1024 && document.getElementById('sidebar').classList.contains('sidebar-open')) {
        toggleSidebar();
    }
}

// Modals
function openModal(id) {
    if (id === 'habit-modal') resetHabitForm();
    document.getElementById(id).classList.remove('hidden');
}
function closeModal(id) { document.getElementById(id).classList.add('hidden'); }
function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function setHabitFormFeedback(message = '', type = 'success') {
    const feedback = document.getElementById('habit-form-feedback');
    if (!feedback) return;
    if (!message) {
        feedback.textContent = '';
        feedback.classList.add('hidden');
        feedback.classList.remove('bg-red-500/20', 'text-red-300', 'bg-green-500/20', 'text-green-300');
        return;
    }

    feedback.textContent = message;
    feedback.classList.remove('hidden', 'bg-red-500/20', 'text-red-300', 'bg-green-500/20', 'text-green-300');
    if (type === 'error') {
        feedback.classList.add('bg-red-500/20', 'text-red-300');
    } else {
        feedback.classList.add('bg-green-500/20', 'text-green-300');
    }
}

// --- API Calls & Auth ---
function updateSessionUI(user) {
    document.getElementById('user-display-name').textContent = user.name;
    document.getElementById('dash-greeting-name').textContent = user.name;
}

async function checkSession(showDashboardView = true) {
    try {
        const res = await fetch('/api/session');
        const data = await res.json();
        if (data.logged_in) {
            updateSessionUI(data.user);
            if (showDashboardView) showDashboard();
        } else {
            showAuth();
        }
    } catch(err) { console.error(err); }
}

loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;
    const errObj = document.getElementById('login-error');
    try {
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        const data = await res.json();
        if (res.ok) {
            errObj.classList.add('hidden');
            window.location.reload();
        } else {
            errObj.textContent = data.error;
            errObj.classList.remove('hidden');
        }
    } catch(e) { errObj.textContent = "Error"; errObj.classList.remove('hidden'); }
});

signupForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const name = document.getElementById('signup-name').value;
    const username = document.getElementById('signup-username').value;
    const email = document.getElementById('signup-email').value;
    const password = document.getElementById('signup-password').value;
    const dob = document.getElementById('signup-dob').value;
    const errObj = document.getElementById('signup-error');
    try {
        const res = await fetch('/api/signup', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({name, username, email, password, dob})
        });
        const data = await res.json();
        if (res.ok) {
            errObj.classList.add('hidden');
            toggleCard();
            document.getElementById('login-username').value = username;
        } else {
            errObj.textContent = data.error;
            errObj.classList.remove('hidden');
        }
    } catch(e) { errObj.textContent = "Error"; errObj.classList.remove('hidden'); }
});

logoutBtn.addEventListener('click', async () => {
    await fetch('/api/logout', { method: 'POST' });
    window.location.reload();
});

// --- Dashboard ---
function latestMoodLabel(data) {
    if (!data.has_mood_data || !data.mood_scores.length) return 'Not tracked';
    const latest = data.mood_scores[data.mood_scores.length - 1];
    if (latest >= 70) return 'Positive';
    if (latest <= 35) return 'Low';
    return 'Neutral';
}

function dashboardSnapshot(data) {
    const risk = (data.latest_risk || 'Low').toLowerCase();
    const habitRate = data.total_habits ? data.completed_today / Math.max(data.total_habits, 1) : 0;
    const recentMood = data.mood_scores.length ? data.mood_scores[data.mood_scores.length - 1] : null;

    if (risk === 'high' || recentMood !== null && recentMood <= 30) {
        return {
            label: 'Needs Attention',
            desc: 'Your recent signals suggest today may need gentler goals and extra support. Consider journaling, reaching out, or booking support if this continues.',
        };
    }
    if (risk === 'moderate' || habitRate < 0.5 && data.total_habits > 0 || recentMood !== null && recentMood < 50) {
        return {
            label: 'Steady Support',
            desc: 'Your dashboard shows mixed signals. A small routine, a journal check-in, or one calming step can help stabilize the day.',
        };
    }
    if (data.has_mood_data || data.total_habits > 0) {
        return {
            label: 'Stable',
            desc: 'Your recent check-ins look relatively steady. Keep tracking your habits and mood to maintain the pattern.',
        };
    }
    return {
        label: 'Getting Started',
        desc: 'Add a journal entry, complete habits, or take an assessment to build your snapshot.',
    };
}

function dashboardFocus(data) {
    const risk = (data.latest_risk || 'Low').toLowerCase();
    if (risk === 'high') {
        return {
            title: 'Prioritize support',
            desc: 'Your latest assessment risk is high. Consider booking professional support or talking to someone you trust today.',
            button: 'Open Booking',
            view: 'booking',
        };
    }
    if (!data.has_mood_data) {
        return {
            title: 'Start with a check-in',
            desc: 'Write one journal entry today so Mindly can understand your recent mood pattern.',
            button: 'Open Journal',
            view: 'journal',
        };
    }
    if (data.total_habits > 0 && data.completed_today < data.total_habits) {
        return {
            title: 'Complete one habit',
            desc: 'You still have habits left today. Marking even one small habit can build momentum.',
            button: 'Open Habit Tracker',
            view: 'habits',
        };
    }
    return {
        title: 'Reflect on what worked',
        desc: 'You have activity logged today. Capture what helped so you can repeat it tomorrow.',
        button: 'Open Journal',
        view: 'journal',
    };
}

async function fetchDashboardData() {
    try {
        const todayParam = formatLocalDate(new Date());
        const res = await fetch(`/api/dashboard?today=${todayParam}`);
        if (!res.ok) return;
        const data = await res.json();
        
        document.getElementById('dash-risk').textContent = data.latest_risk.toUpperCase();
        document.getElementById('dash-streak').textContent = data.habit_streak;
        document.getElementById('dash-completed').textContent = data.completed_today;
        document.getElementById('dash-total').textContent = data.total_habits;
        document.getElementById('dash-best-day').textContent = data.best_day_insight;
        document.getElementById('dash-time-pattern').textContent = data.time_pattern_insight;
        const snapshot = dashboardSnapshot(data);
        const focus = dashboardFocus(data);
        document.getElementById('dash-snapshot-label').textContent = snapshot.label;
        document.getElementById('dash-snapshot-desc').textContent = snapshot.desc;
        document.getElementById('dash-recent-mood').textContent = latestMoodLabel(data);
        document.getElementById('dash-focus-title').textContent = focus.title;
        document.getElementById('dash-focus-desc').textContent = focus.desc;
        document.getElementById('dash-focus-btn').textContent = focus.button;
        document.getElementById('dash-focus-btn').onclick = () => switchView(focus.view);
    } catch (err) { console.error(err); }
}

// --- Assessment ---
async function loadAssessmentOptions() {
    const container = document.getElementById('assessment-questions');
    if (!assessmentConfig) {
        const res = await fetch('/api/assessment/questions');
        assessmentConfig = await res.json();
    }
    if (container.children.length > 0) return;

    const renderGroup = (items, prefix, title) => {
        container.innerHTML += `<div class="text-xs uppercase tracking-[0.24em] text-gray-400 pt-2">${title}</div>`;
        items.forEach((item, index) => {
            const options = assessmentConfig.options.map(option => `
                <label class="flex items-center gap-1 cursor-pointer text-xs">
                    <input type="radio" name="${prefix}${index}" value="${option.value}" onchange="checkAllAns()" class="accent-neon-blue">
                    ${option.label}
                </label>
            `).join('');
            container.innerHTML += `
                <div class="p-3 bg-black/20 rounded">
                    <p class="mb-3 text-sm">${index + 1}. ${item.text}</p>
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-3">${options}</div>
                </div>`;
        });
    };

    renderGroup(assessmentConfig.phq9, 'phq9_', 'PHQ-9 Depression Screening');
    renderGroup(assessmentConfig.gad7, 'gad7_', 'GAD-7 Anxiety Screening');
}

function checkAllAns() {
    if (!assessmentConfig) return;
    const expected = assessmentConfig.phq9.length + assessmentConfig.gad7.length;
    const checked = document.querySelectorAll('#assessment-questions input[type="radio"]:checked').length;
    document.getElementById('assessment-submit').disabled = (checked < expected);
    document.getElementById('assessment-submit').classList.toggle('opacity-50', checked < expected);
}

document.getElementById('assessment-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const phq9_answers = assessmentConfig.phq9.map((_, index) => parseInt(document.querySelector(`input[name="phq9_${index}"]:checked`).value));
    const gad7_answers = assessmentConfig.gad7.map((_, index) => parseInt(document.querySelector(`input[name="gad7_${index}"]:checked`).value));
    const res = await fetch('/api/assessment', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({phq9_answers, gad7_answers})
    });
    const data = await res.json();
    
    document.getElementById('assessment-form').parentElement.classList.add('hidden');
    const resDiv = document.getElementById('assessment-result');
    resDiv.classList.remove('hidden');
    document.getElementById('assessment-risk-disp').textContent = data.risk.toUpperCase();
    document.getElementById('assessment-score-disp').textContent = `PHQ-9: ${data.phq9_score} | GAD-7: ${data.gad7_score} | Combined: ${data.score}`;
});

function resetAssessment() {
    const form = document.getElementById('assessment-form');
    form.reset();
    form.parentElement.classList.remove('hidden');
    document.getElementById('assessment-result').classList.add('hidden');
    checkAllAns();
}


// --- Journal ---
function getDaysInMonth(month, year) { return new Date(year, month + 1, 0).getDate(); }
const monthNames = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const journalMoodScores = {
    Sad: 1,
    Angry: 2,
    Anxious: 3,
    Neutral: 4,
    Happy: 5
};
const journalMoodLabels = {
    1: 'Sad',
    2: 'Angry',
    3: 'Anxious',
    4: 'Neutral',
    5: 'Happy'
};

function renderJournalMoodChart(journals = []) {
    const canvas = document.getElementById('journal-mood-chart');
    const emptyState = document.getElementById('journal-mood-empty');
    const monthLabel = document.getElementById('journal-mood-month-label');
    if (!canvas) return;

    if (monthLabel) monthLabel.textContent = `${monthNames[currentMonth]} ${currentYear}`;

    const daysInMonth = getDaysInMonth(currentMonth, currentYear);
    const monthPrefix = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}-`;
    const monthJournals = journals
        .filter(journal => journal.date && journal.date.startsWith(monthPrefix))
        .filter(journal => journalMoodScores[journal.emotion])
        .sort((a, b) => a.date.localeCompare(b.date));
    const moodByDay = Object.fromEntries(
        monthJournals.map(journal => [parseDateString(journal.date).getDate(), journalMoodScores[journal.emotion]])
    );
    const labels = Array.from({ length: daysInMonth }, (_, index) => index + 1);
    const values = labels.map(day => moodByDay[day] || null);

    if (journalMoodChart) {
        journalMoodChart.destroy();
        journalMoodChart = null;
    }

    if (!monthJournals.length) {
        if (emptyState) emptyState.classList.remove('hidden');
        return;
    }

    if (emptyState) emptyState.classList.add('hidden');

    const ctx = canvas.getContext('2d');
    journalMoodChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Mood',
                data: values,
                borderColor: '#79c6c7',
                backgroundColor: 'rgba(121, 198, 199, 0.18)',
                pointBackgroundColor: context => {
                    const value = context.raw;
                    if (value === journalMoodScores.Happy) return '#22c55e';
                    if (value === journalMoodScores.Neutral) return '#79c6c7';
                    if (value === journalMoodScores.Anxious) return '#f59e0b';
                    if (value === journalMoodScores.Angry) return '#ef4444';
                    return '#e584b8';
                },
                pointBorderColor: '#fff',
                pointRadius: context => context.raw === null ? 0 : 6,
                pointHoverRadius: context => context.raw === null ? 0 : 8,
                tension: 0.35,
                fill: false,
                spanGaps: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    min: 1,
                    max: 5,
                    ticks: {
                        stepSize: 1,
                        color: '#aaa',
                        callback: value => journalMoodLabels[value] || ''
                    },
                    grid: { color: 'rgba(255,255,255,0.08)' }
                },
                x: {
                    title: { display: true, text: 'Dates of the month', color: '#aaa' },
                    ticks: {
                        color: '#aaa',
                        autoSkip: false,
                        maxRotation: 0,
                        minRotation: 0
                    },
                    grid: { display: false }
                }
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        title: items => items.length ? `Date: ${items[0].label}` : '',
                        label: item => `Mood: ${journalMoodLabels[item.raw] || item.raw}`
                    }
                }
            }
        }
    });
}

async function initCalendar() {
    const todayStr = formatLocalDate(new Date());
    if (!selectedDateStr) {
        selectedDateStr = todayStr;
        const today = new Date();
        currentMonth = today.getMonth();
        currentYear = today.getFullYear();
    }

    document.getElementById('calendar-month-year').textContent = `${monthNames[currentMonth]} ${currentYear}`;
    const daysContainer = document.getElementById('calendar-days');
    daysContainer.innerHTML = '';
    
    let firstDay = new Date(currentYear, currentMonth, 1).getDay();
    let days = getDaysInMonth(currentMonth, currentYear);
    
    for(let pos=0; pos<firstDay; pos++) daysContainer.innerHTML += `<div></div>`;
    
    // Highlight days with entries
    let journals = [];
    try {
        const r = await fetch('/api/journals');
        journals = await r.json();
    } catch(e){}

    const journalDates = journals.map(j => j.date);
    renderJournalMoodChart(journals);

    for(let d=1; d<=days; d++) {
        let fullDate = `${currentYear}-${String(currentMonth+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
        let hasEntry = journalDates.includes(fullDate);
        let colorClass = hasEntry ? 'bg-neon-purple text-white shadow-[0_0_10px_rgba(176,38,255,0.5)]' : 'bg-black/20 text-gray-300 hover:bg-white/10 cursor-pointer';
        
        // Highlight selected
        if (fullDate === selectedDateStr) colorClass += ' border border-white';

        daysContainer.innerHTML += `<div class="p-2 rounded-lg transition-all ${colorClass}" onclick="selectDate('${fullDate}')">${d}</div>`;
    }
}

function setJournalFeedback(message, type = 'success') {
    const feedback = document.getElementById('journal-feedback');
    if (!feedback) return;

    feedback.classList.remove('hidden', 'bg-red-500/20', 'text-red-300', 'border', 'border-red-500/30', 'bg-green-500/20', 'text-green-300', 'border-green-500/30');
    if (type === 'error') {
        feedback.classList.add('bg-red-500/20', 'text-red-300', 'border', 'border-red-500/30');
    } else {
        feedback.classList.add('bg-green-500/20', 'text-green-300', 'border', 'border-green-500/30');
    }
    feedback.textContent = message;
}

function changeMonth(dir) {
    currentMonth += dir;
    if(currentMonth > 11) { currentMonth=0; currentYear++; }
    if(currentMonth < 0) { currentMonth=11; currentYear--; }
    initCalendar();
}

function renderJournalImagesPreview(images = []) {
    const preview = document.getElementById('journal-images-preview');
    if (!preview) return;

    const visibleImages = images
        .map((img, index) => ({ img, slot: index + 1 }))
        .filter(item => item.img && !removedJournalImageSlots.has(item.slot));

    if (!visibleImages.length) {
        preview.innerHTML = '<p class="text-xs text-gray-500">No saved images for this entry.</p>';
        return;
    }

    preview.innerHTML = visibleImages.map(({ img, slot }) =>
        `<div class="journal-image-edit group relative h-24 w-24 overflow-hidden rounded-lg shadow">
            <img src="${img}" onclick="openJournalImage(this.src)" class="h-full w-full object-cover cursor-zoom-in transition-transform" alt="Saved journal attachment">
            <div class="journal-image-actions absolute inset-0 flex flex-col items-center justify-center gap-2 bg-black/70 p-2 opacity-0 transition-opacity pointer-events-none">
                <button type="button" onclick="event.stopPropagation(); replaceJournalImage(${slot})" class="w-full rounded bg-white/20 px-2 py-1 text-[11px] font-bold text-white hover:bg-white/35">Replace</button>
                <button type="button" onclick="event.stopPropagation(); removeJournalImage(${slot})" class="w-full rounded bg-red-500/85 px-2 py-1 text-[11px] font-bold text-white hover:bg-red-500">Remove</button>
            </div>
        </div>`
    ).join('');
}

function replaceJournalImage(slot) {
    const input = document.getElementById(`journal-img${slot}`);
    if (!input) return;
    input.click();
}

function removeJournalImage(slot) {
    removedJournalImageSlots.add(slot);
    const input = document.getElementById(`journal-img${slot}`);
    if (input) input.value = '';
    renderJournalImagesPreview(currentJournalEntry?.images || []);
}

function openJournalImage(src) {
    const modal = document.getElementById('journal-image-modal');
    const image = document.getElementById('journal-image-modal-img');
    if (!modal || !image) return;
    image.src = src;
    modal.classList.remove('hidden');
}

function closeJournalImage(event) {
    if (event && event.target && event.target.id !== 'journal-image-modal') return;
    const modal = document.getElementById('journal-image-modal');
    const image = document.getElementById('journal-image-modal-img');
    if (!modal || !image) return;
    modal.classList.add('hidden');
    image.src = '';
}

async function selectDate(dateStr) {
    selectedDateStr = dateStr;
    initCalendar();
    const feedback = document.getElementById('journal-feedback');
    if (feedback) {
        feedback.classList.add('hidden');
        feedback.textContent = '';
    }
    document.getElementById('journal-date-header').textContent = `Entry for ${dateStr}`;
    document.getElementById('journal-date-input').value = dateStr;
    
    // Check if journal exists
    const res = await fetch(`/api/journals?date=${dateStr}`);
    const data = await res.json();
    
    if (data) {
        currentJournalEntry = data;
        removedJournalImageSlots.clear();
        document.getElementById('journal-form').classList.add('hidden');
        document.getElementById('journal-read').classList.remove('hidden');
        document.getElementById('read-text').textContent = data.text;
        const confidenceText = data.emotion_confidence ? ` (${Math.round(data.emotion_confidence * 100)}% confidence)` : '';
        const sourceText = data.emotion_source === 'ml' ? 'AI detected mood' : 'Detected mood';
        document.getElementById('read-emotion').textContent = `${sourceText}: ${data.emotion}${confidenceText}`;
        
        const imgsDiv = document.getElementById('read-images');
        imgsDiv.innerHTML = '';
        data.images.forEach(img => {
            if(img) imgsDiv.innerHTML += `<img src="${img}" onclick="openJournalImage(this.src)" class="h-24 w-24 object-cover rounded shadow cursor-zoom-in hover:scale-105 transition-transform" alt="Journal memory attachment">`;
        });
    } else {
        currentJournalEntry = null;
        removedJournalImageSlots.clear();
        document.getElementById('journal-read').classList.add('hidden');
        document.getElementById('journal-form').classList.remove('hidden');
        document.getElementById('journal-form').reset();
        document.getElementById('journal-text').value = '';
        renderJournalImagesPreview([]);
    }
}

function editJournal() {
    removedJournalImageSlots.clear();
    if (currentJournalEntry) {
        document.getElementById('journal-date-input').value = currentJournalEntry.date || selectedDateStr;
        document.getElementById('journal-text').value = currentJournalEntry.text || '';
        document.getElementById('journal-img1').value = '';
        document.getElementById('journal-img2').value = '';
        document.getElementById('journal-img3').value = '';
        renderJournalImagesPreview(currentJournalEntry.images || []);
    }
    document.getElementById('journal-read').classList.add('hidden');
    document.getElementById('journal-form').classList.remove('hidden');
}

document.getElementById('journal-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const saveButton = e.currentTarget.querySelector('button[type="submit"]');
    const saveDate = document.getElementById('journal-date-input').value || selectedDateStr || formatLocalDate(new Date());
    if (!saveDate) {
        setJournalFeedback('Select a date before saving your journal entry.', 'error');
        return;
    }

    const fd = new FormData();
    fd.append('date', saveDate);
    fd.append('text', document.getElementById('journal-text').value);
    
    if(document.getElementById('journal-img1').files[0]) fd.append('image1', document.getElementById('journal-img1').files[0]);
    if(document.getElementById('journal-img2').files[0]) fd.append('image2', document.getElementById('journal-img2').files[0]);
    if(document.getElementById('journal-img3').files[0]) fd.append('image3', document.getElementById('journal-img3').files[0]);
    if (removedJournalImageSlots.size) fd.append('remove_images', Array.from(removedJournalImageSlots).join(','));

    if (saveButton) saveButton.disabled = true;
    try {
        const res = await fetch('/api/journals', { method: 'POST', body: fd });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            setJournalFeedback(data.error || 'Unable to save journal entry.', 'error');
            return;
        }

        selectedDateStr = saveDate;
        removedJournalImageSlots.clear();
        const confidenceText = data.emotion_confidence ? ` (${Math.round(data.emotion_confidence * 100)}% confidence)` : '';
        setJournalFeedback(`${data.message || 'Journal entry saved successfully.'} Mood detected: ${data.emotion || 'Neutral'}${confidenceText}.`);
        await selectDate(saveDate);
        await fetchDashboardData();
    } catch (error) {
        console.error(error);
        setJournalFeedback('Network error while saving journal entry.', 'error');
    } finally {
        if (saveButton) saveButton.disabled = false;
    }
});


// --- Habit Tracker ---
function renderHabitsList() {
    const list = document.getElementById('habits-list');
    const header = document.getElementById('habit-grid-header');
    if (!list) return;

    list.innerHTML = '';
    if (header) {
        header.innerHTML = '<div>Habit</div>';
    }

    if (currentHabits.length === 0) {
        list.innerHTML = '<p class="text-sm text-gray-500 text-center py-4">No habits added. Click + Add Habit to start.</p>';
        return;
    }

    const week = getCurrentWeekDates();

    if (header) {
        header.innerHTML = `<div>Habit</div>` + week.map(date => {
            const dt = parseDateString(date);
            return `<div class="text-center">${dt.getDate()}/${dt.getMonth() + 1}</div>`;
        }).join('');
    }

    currentHabits.forEach(h => {
        let row = `<div class="habit-grid py-2 border-b border-white/5 hover:bg-white/5 transition-all">
            <div class="truncate pr-2 cursor-pointer text-neon-blue hover:underline" onclick="openHabitDetail(${h.id})">${h.name}</div>`;
        
        week.forEach(date => {
            let log = habitLogs.find(l => l.id === h.id && l.date === date); // wait, id returned is habit id, let's fix backend logic assumption
            // In backend: "SELECT h.id, hl.date, hl.status" meaning l.id is habit id.
            let st = log ? log.status : '';
            let cClass = st==='Complete'?'complete':(st==='Skip'?'skip':(st==='Fail'?'fail':''));
            let icon = st==='Complete'?'✔':(st==='Skip'?'→':(st==='Fail'?'✖':''));
            row += `<div class="flex justify-center">
                        <div class="habit-cell ${cClass}" onclick="toggleHabitLog(${h.id}, '${date}', '${st}')">${icon}</div>
                    </div>`;
        });
        row += `</div>`;
        list.innerHTML += row;
    });
}

async function loadHabits() {
    const list = document.getElementById('habits-list');
    if (!list) return;
    list.innerHTML = 'Loading...';

    const [resH, resL] = await Promise.all([ fetch('/api/habits'), fetch('/api/habits/log') ]);
    if (!resH.ok || !resL.ok) {
        throw new Error('Unable to refresh habits');
    }

    currentHabits = await resH.json();
    habitLogs = await resL.json();
    renderHabitsList();

    try {
        await loadHabitStats();
    } catch (error) {
        console.error('Habit stats refresh failed', error);
    }
}

let weeklyChartInst = [];
let monthlyChartInst = [];

function prepareHabitChart(canvas) {
    if (!canvas) return null;

    const parent = canvas.parentElement;
    if (parent) {
        canvas.style.width = '100%';
        canvas.style.height = '100%';
        canvas.width = parent.clientWidth;
        canvas.height = parent.clientHeight;
    }

    return canvas.getContext('2d');
}

function habitChartOptions({ maxTicksLimit = 7 } = {}) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        resizeDelay: 100,
        layout: {
            padding: { left: 4, right: 8, top: 4, bottom: 0 }
        },
        scales: {
            y: {
                beginAtZero: true,
                min: 0,
                max: 1,
                ticks: { stepSize: 1, color: '#aaa', callback: value => value === 1 ? 'Done' : 'Miss' },
                grid: { color: 'rgba(255,255,255,0.08)' }
            },
            x: {
                ticks: {
                    color: '#aaa',
                    autoSkip: true,
                    maxRotation: 0,
                    minRotation: 0,
                    maxTicksLimit,
                },
                grid: { display: false }
            }
        },
        plugins: {
            legend: {
                position: 'bottom',
                labels: {
                    color: '#fff',
                    boxWidth: 12,
                    padding: 16
                }
            }
        }
    };
}

function parseDateString(dateStr) {
    const [year, month, day] = dateStr.split('-').map(Number);
    return new Date(year, month - 1, day);
}

function formatHabitDateLabel(dateStr) {
    const dt = parseDateString(dateStr);
    return `${dt.getDate()}/${dt.getMonth() + 1}`;
}

function formatMonthlyHabitDateLabel(dateStr) {
    const dt = parseDateString(dateStr);
    return dt.toLocaleString('en-US', { month: 'short' });
}

function formatLocalDate(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

function getCurrentWeekDates() {
    const today = new Date();
    const mondayOffset = today.getDay() === 0 ? -6 : 1 - today.getDay();
    const weekStart = new Date(today);
    weekStart.setHours(0, 0, 0, 0);
    weekStart.setDate(today.getDate() + mondayOffset);

    return Array.from({ length: 7 }, (_, index) => {
        const day = new Date(weekStart);
        day.setDate(weekStart.getDate() + index);
        return formatLocalDate(day);
    });
}

function habitColor(index) {
    const palette = [
        '#00F3FF', '#B026FF', '#22C55E', '#F59E0B', '#EF4444',
        '#3B82F6', '#EC4899', '#14B8A6', '#EAB308', '#A855F7'
    ];
    return palette[index % palette.length];
}

function renderHabitCombinedChart(containerId, labels, series, chartStore, maxTicksLimit) {
    const container = document.getElementById(containerId);
    if (!container) return;

    chartStore.forEach(chart => chart.destroy());
    chartStore.length = 0;

    if (!series.length) {
        container.innerHTML = '<p class="text-sm text-gray-500">No habit data yet.</p>';
        return;
    }

    container.innerHTML = `
        <div class="relative w-full h-[260px] min-w-0 overflow-hidden">
            <canvas id="${containerId}-canvas" class="w-full h-full"></canvas>
        </div>
    `;

    const canvas = document.getElementById(`${containerId}-canvas`);
    const ctx = prepareHabitChart(canvas);
    if (!ctx) return;

    const datasets = series.map((item, index) => {
        const color = habitColor(index);
        const isMonthlyChart = containerId.includes('monthly');
        return {
            label: item.label,
            data: item.data,
            backgroundColor: `${color}B3`,
            borderColor: color,
            borderWidth: 1,
            borderRadius: 6,
            maxBarThickness: isMonthlyChart ? 14 : 28,
            categoryPercentage: isMonthlyChart ? 0.9 : 0.8,
            barPercentage: isMonthlyChart ? 0.95 : 0.9,
        };
    });

    const isMonthlyChart = containerId.includes('monthly');
    const baseOptions = habitChartOptions({ maxTicksLimit });

    const chart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets
        },
        options: {
            ...baseOptions,
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                ...baseOptions.scales,
                y: isMonthlyChart ? {
                    beginAtZero: true,
                    ticks: { color: '#aaa', precision: 0 },
                    grid: { color: 'rgba(255,255,255,0.08)' }
                } : baseOptions.scales.y,
                x: {
                    ...baseOptions.scales.x,
                    ticks: {
                        ...baseOptions.scales.x.ticks,
                        autoSkip: !isMonthlyChart
                    }
                }
            }
        }
    });

    chartStore.push(chart);
}

async function loadHabitStats() {
    try {
        const res = await fetch('/api/habits/stats');
        const data = await res.json();
        renderHabitCombinedChart(
            'weekly-habit-charts',
            data.weekly.labels.map(formatHabitDateLabel),
            data.weekly.datasets,
            weeklyChartInst,
            7
        );
        renderHabitCombinedChart(
            'monthly-habit-charts',
            data.monthly.labels,
            data.monthly.datasets,
            monthlyChartInst,
            data.monthly.labels.length
        );

        requestAnimationFrame(() => {
            weeklyChartInst.forEach(chart => chart.resize());
            monthlyChartInst.forEach(chart => chart.resize());
        });
    } catch(e) { console.log(e); }
}

async function toggleHabitLog(hid, date, currentStatus) {
    let nextStatus = 'Complete';
    if(currentStatus === 'Complete') nextStatus = 'Skip';
    else if(currentStatus === 'Skip') nextStatus = 'Fail';
    else if(currentStatus === 'Fail') nextStatus = 'Complete';
    
    await fetch('/api/habits/log', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({habit_id: hid, date, status: nextStatus})
    });
    await loadHabits(); // reload UI
}

// Add habit
function resetHabitForm() {
    const form = document.getElementById('add-habit-form');
    if (!form) return;
    form.reset();
    setHabitFormFeedback('');
}

document.getElementById('add-habit-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const submitButton = e.currentTarget.querySelector('button[type="submit"]');
    const data = {
        name: document.getElementById('hab-name').value,
        freq: document.getElementById('hab-freq').value,
        goal: document.getElementById('hab-goal').value,
        time_of_day: document.getElementById('hab-tod').value,
        start_date: document.getElementById('hab-start').value,
        reminder_time: document.getElementById('hab-time').value
    };
    if (submitButton) submitButton.disabled = true;

    try {
        const res = await fetch('/api/habits', {
            method: 'POST',
            headers: {'Content-Type':'application/json'},
            body: JSON.stringify(data)
        });
        const result = await res.json().catch(() => ({}));

        if (!res.ok) {
            setHabitFormFeedback(result.error || 'Unable to add habit right now.', 'error');
            return;
        }

        if (result.habit) {
            currentHabits = [result.habit, ...currentHabits.filter(h => h.id !== result.habit.id)];
        }

        e.currentTarget.reset();
        closeModal('habit-modal');
        renderHabitsList();

        try {
            await loadHabits();
        } catch (error) {
            console.error('Habit refresh failed after save', error);
        }
    } catch (error) {
        console.error('Habit save failed', error);
        setHabitFormFeedback('Error while saving the habit.', 'error');
    } finally {
        if (submitButton) submitButton.disabled = false;
    }
});

let currentHabitDetailId = null;
function openHabitDetail(id) {
    currentHabitDetailId = id;
    let h = currentHabits.find(x => x.id === id);
    if(!h) return;
    document.getElementById('dh-name').textContent = h.name;
    
    let logs = habitLogs.filter(l => l.id === id);
    let comp = logs.filter(l => l.status === 'Complete').length;
    let skip = logs.filter(l => l.status === 'Skip').length;
    let fail = logs.filter(l => l.status === 'Fail').length;
    
    document.getElementById('dh-comp').textContent = comp;
    document.getElementById('dh-skip').textContent = skip;
    document.getElementById('dh-fail').textContent = fail;
    document.getElementById('dh-streak').textContent = comp; // simplified
    
    openModal('habit-detail-modal');
}

document.getElementById('btn-del-habit').addEventListener('click', async () => {
    if(!currentHabitDetailId) return;
    if(confirm('Delete habit forever?')) {
        await fetch(`/api/habits/${currentHabitDetailId}`, {method: 'DELETE'});
        closeModal('habit-detail-modal');
        loadHabits();
    }
});


// --- Reminders ---
async function loadReminders() {
    const list = document.getElementById('reminders-list');
    list.innerHTML = 'Loading...';
    try {
        const res = await fetch('/api/reminders');
        const data = await res.json();
        list.innerHTML = '';
        if(data.length===0){
            list.innerHTML='<p class="text-gray-500">No reminders.</p>';
            return;
        }
        data.forEach(r => {
            let cls = r.status === 'done' ? 'line-through text-gray-500 opacity-50' : '';
            list.innerHTML += `
            <div class="flex items-center justify-between p-3 bg-black/20 rounded">
                <div class="flex items-center gap-3 ${cls}">
                    <input type="checkbox" ${r.status==='done'?'checked':''} onchange="checkRem(${r.id})" class="accent-neon-blue w-4 h-4 cursor-pointer">
                    <div>
                        <div class="font-bold">${r.title}</div>
                        <div class="text-xs">${r.date} at ${r.time}</div>
                    </div>
                </div>
                <button onclick="delRem(${r.id})" class="text-red-400 hover:text-red-300"><i class="fas fa-trash"></i></button>
            </div>
            `;
        });
    } catch(e) {}
}

async function checkRem(id) { await fetch(`/api/reminders/${id}`, {method: 'PUT'}); loadReminders(); }
async function delRem(id) { await fetch(`/api/reminders/${id}`, {method: 'DELETE'}); loadReminders(); }

document.getElementById('add-reminder-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    await fetch('/api/reminders', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
            title: document.getElementById('rem-title').value,
            date: document.getElementById('rem-date').value,
            time: document.getElementById('rem-time').value
        })
    });
    closeModal('reminder-modal');
    loadReminders();
});


// --- Profile ---
async function loadProfile() {
    const res = await fetch('/api/profile');
    if(!res.ok) return;
    const data = await res.json();
    document.getElementById('prof-name').value = data.name;
    document.getElementById('prof-username').value = data.username;
    document.getElementById('prof-email').value = data.email;
    document.getElementById('prof-dob').value = data.dob;
    document.getElementById('prof-msg').textContent = "";
}

document.getElementById('profile-form').addEventListener('submit', async(e) => {
    e.preventDefault();
    let msg = document.getElementById('prof-msg');
    const res = await fetch('/api/profile', {
        method: 'PUT',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
            name: document.getElementById('prof-name').value,
            username: document.getElementById('prof-username').value,
            email: document.getElementById('prof-email').value,
            dob: document.getElementById('prof-dob').value
        })
    });
    if(res.ok) {
        msg.textContent = "Saved successfully!";
        msg.className = "text-sm text-center mt-2 text-green-400";
        document.getElementById('user-display-name').textContent = document.getElementById('prof-name').value;
    } else {
        msg.textContent = "Error saving profile.";
        msg.className = "text-sm text-center mt-2 text-red-400";
    }
});


// --- Recommendations ---
async function loadRecommendations() {
    const recDiv = document.getElementById('rec-content');
    recDiv.innerHTML = 'Loading insights...';
    try {
        const res = await fetch('/api/recommendations');
        const data = await res.json();
        const suggestionCards = data.suggestions.map(item => `
            <div class="border border-white/10 rounded-2xl p-5 bg-black/10">
                <div class="text-xs uppercase tracking-[0.24em] text-gray-400 mb-2">${item.type}</div>
                <h4 class="text-xl font-bold mb-2">${item.title}</h4>
                <p class="text-gray-300">${item.desc}</p>
            </div>
        `).join('');
        recDiv.innerHTML = `
            <div class="mb-6">
                <div class="text-xs uppercase tracking-[0.24em] text-gray-400 mb-2">Current Risk</div>
                <div class="text-3xl font-bold mb-2">${data.current_risk}</div>
                <p class="text-gray-300">${data.predicted_mood.prediction_insight || data.predicted_mood.insight}</p>
            </div>
            <div class="grid gap-4">${suggestionCards}</div>
        `;
    } catch(e) { recDiv.innerHTML = "Error loading recommendations."}
}


// --- Contact & Support ---
const contactForm = document.getElementById('contact-form');
if(contactForm) {
    contactForm.addEventListener('submit', async(e) => {
        e.preventDefault();
        const btn = document.getElementById('contact-submit-btn');
        const feedback = document.getElementById('contact-feedback');
        
        btn.disabled = true;
        btn.innerHTML = '<span>Sending...</span> <i class="fas fa-spinner fa-spin"></i>';
        
        const data = {
            name: document.getElementById('contact-name').value,
            email: document.getElementById('contact-email').value,
            message: document.getElementById('contact-message').value
        };
        
        try {
            const res = await fetch('/api/contact', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(data)
            });
            const resData = await res.json();
            
            feedback.classList.remove('hidden', 'bg-red-500/20', 'text-red-400', 'bg-green-500/20', 'text-green-400');
            if (res.ok) {
                feedback.classList.add('bg-green-500/20', 'text-green-400');
                feedback.textContent = resData.message || "Message sent successfully!";
                contactForm.reset();
            } else {
                feedback.classList.add('bg-red-500/20', 'text-red-400');
                feedback.textContent = resData.error || "Error sending message.";
            }
        } catch(err) {
            feedback.classList.remove('hidden', 'bg-red-500/20', 'text-red-400', 'bg-green-500/20', 'text-green-400');
            feedback.classList.add('bg-red-500/20', 'text-red-400');
            feedback.textContent = "Network error occurred.";
        } finally {
            btn.disabled = false;
            btn.innerHTML = '<span>Send Message</span> <i class="fas fa-paper-plane"></i>';
        }
    });
}


// --- Booking ---
const bookingForm = document.getElementById('booking-form');
const bookingServiceInput = document.getElementById('booking-service');
const bookingNeedInput = document.getElementById('booking-need');
const bookingFeedback = document.getElementById('booking-feedback');
const bookingProviderSection = document.getElementById('booking-provider-section');
const bookingProviderGrid = document.getElementById('booking-provider-grid');
const bookingProviderTitle = document.getElementById('booking-provider-title');
const bookingProviderSubtitle = document.getElementById('booking-provider-subtitle');
const bookingSelectedName = document.getElementById('booking-selected-name');
const bookingSelectedRole = document.getElementById('booking-selected-role');
const bookingSelectedAddress = document.getElementById('booking-selected-address');
const bookingSelectedMaps = document.getElementById('booking-selected-maps');

const BOOKING_SERVICE_META = {
    'Therapy': {
        price: '₹2300/session',
        subtitle: 'Therapy professionals in Hyderabad',
        desc: 'Choose a counselling psychologist for stress, anxiety, burnout, emotional processing, and steady therapeutic support.',
        need: 'Stress and anxiety'
    },
    'Diagnosis': {
        price: '₹2700/session',
        subtitle: 'Diagnostic psychologists in Hyderabad',
        desc: 'Choose a clinical psychologist for diagnostic clarity, structured evaluation, and deeper assessment.',
        need: 'Need diagnostic clarity'
    },
    "Couple's Counselling": {
        price: '₹2500/session',
        subtitle: "Couple's counselling professionals in Hyderabad",
        desc: 'Choose a relationship-focused professional for communication, conflict repair, emotional reconnection, and couple support.',
        need: "Couple's support"
    }
};

const BOOKING_PROVIDERS = [
    { id: 'therapy-1', service: 'Therapy', name: 'Dr. Ananya Rao', role: 'Counselling Psychologist', address: 'Road No. 12, Banjara Hills, Hyderabad', area: 'Banjara Hills', lat: 17.4156, lng: 78.4347 },
    { id: 'therapy-2', service: 'Therapy', name: 'Dr. Sandeep Varma', role: 'Therapist', address: 'Jubilee Hills Check Post, Jubilee Hills, Hyderabad', area: 'Jubilee Hills', lat: 17.4322, lng: 78.4071 },
    { id: 'therapy-3', service: 'Therapy', name: 'Dr. Meera Nair', role: 'Counselling Psychologist', address: 'Madhapur Main Road, Madhapur, Hyderabad', area: 'Madhapur', lat: 17.4483, lng: 78.3915 },
    { id: 'therapy-4', service: 'Therapy', name: 'Dr. Kavya Iyer', role: 'Therapist', address: 'Gachibowli Junction, Gachibowli, Hyderabad', area: 'Gachibowli', lat: 17.4401, lng: 78.3489 },
    { id: 'therapy-5', service: 'Therapy', name: 'Dr. Rohan Kulkarni', role: 'Counselling Psychologist', address: 'Botanical Garden Road, Kondapur, Hyderabad', area: 'Kondapur', lat: 17.4664, lng: 78.3634 },
    { id: 'therapy-6', service: 'Therapy', name: 'Dr. Shalini Menon', role: 'Therapist', address: 'S.D. Road, Secunderabad, Hyderabad', area: 'Secunderabad', lat: 17.4399, lng: 78.4983 },

    { id: 'diagnosis-1', service: 'Diagnosis', name: 'Dr. Vivek Reddy', role: 'Clinical Psychologist', address: 'Ameerpet Metro Road, Ameerpet, Hyderabad', area: 'Ameerpet', lat: 17.4374, lng: 78.4482 },
    { id: 'diagnosis-2', service: 'Diagnosis', name: 'Dr. Farah Siddiqui', role: 'Clinical Psychologist', address: 'Begumpet Main Road, Begumpet, Hyderabad', area: 'Begumpet', lat: 17.4448, lng: 78.4665 },
    { id: 'diagnosis-3', service: 'Diagnosis', name: 'Dr. Harsha Dev', role: 'Neuropsychologist', address: 'Karkhana Circle, Secunderabad, Hyderabad', area: 'Karkhana', lat: 17.4698, lng: 78.5004 },
    { id: 'diagnosis-4', service: 'Diagnosis', name: 'Dr. Nilofer Khan', role: 'Clinical Psychologist', address: 'Himayatnagar Main Street, Himayatnagar, Hyderabad', area: 'Himayatnagar', lat: 17.4049, lng: 78.4886 },
    { id: 'diagnosis-5', service: 'Diagnosis', name: 'Dr. Aditya Sen', role: 'Clinical Psychologist', address: 'Financial District Road, Nanakramguda, Hyderabad', area: 'Financial District', lat: 17.4189, lng: 78.3428 },
    { id: 'diagnosis-6', service: 'Diagnosis', name: 'Dr. Pooja Srinath', role: 'Assessment Specialist', address: 'KPHB 6th Phase, Kukatpally, Hyderabad', area: 'Kukatpally', lat: 17.4948, lng: 78.3996 },

    { id: 'couple-1', service: "Couple's Counselling", name: 'Dr. Ishita Paul', role: 'Relationship Counsellor', address: 'Film Nagar Road, Jubilee Hills, Hyderabad', area: 'Jubilee Hills', lat: 17.4239, lng: 78.4037 },
    { id: 'couple-2', service: "Couple's Counselling", name: 'Dr. Arjun Malhotra', role: 'Couple Therapist', address: 'Kavuri Hills, Madhapur, Hyderabad', area: 'Madhapur', lat: 17.4409, lng: 78.3985 },
    { id: 'couple-3', service: "Couple's Counselling", name: 'Dr. Neha Joseph', role: 'Marriage Counsellor', address: 'Manikonda Main Road, Manikonda, Hyderabad', area: 'Manikonda', lat: 17.4021, lng: 78.3912 },
    { id: 'couple-4', service: "Couple's Counselling", name: 'Dr. Rahul Fernandes', role: 'Relationship Psychologist', address: 'Masab Tank Cross Road, Masab Tank, Hyderabad', area: 'Masab Tank', lat: 17.4019, lng: 78.4528 },
    { id: 'couple-5', service: "Couple's Counselling", name: 'Dr. Sneha Patel', role: 'Couple Therapist', address: 'Kondapur X Roads, Kondapur, Hyderabad', area: 'Kondapur', lat: 17.4699, lng: 78.3576 },
    { id: 'couple-6', service: "Couple's Counselling", name: 'Dr. Omar Rehman', role: 'Marriage Counsellor', address: 'Tolichowki Main Road, Tolichowki, Hyderabad', area: 'Tolichowki', lat: 17.4043, lng: 78.4278 }
];

let bookingMap = null;
let bookingMapMarkers = [];
let selectedBookingProvider = null;

function buildGoogleMapsUrl(address) {
    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(address)}`;
}

function getBookingProviders(service) {
    return BOOKING_PROVIDERS.filter(provider => provider.service === service);
}

function setBookingFeedback(message = '', type = 'success') {
    if (!bookingFeedback) return;
    bookingFeedback.classList.add('hidden');
    bookingFeedback.classList.remove('text-red-400', 'text-green-400');
    if (!message) return;
    bookingFeedback.textContent = message;
    bookingFeedback.classList.remove('hidden');
    bookingFeedback.classList.add(type === 'error' ? 'text-red-400' : 'text-green-400');
}

function updateSelectedBookingProvider(provider) {
    selectedBookingProvider = provider || null;
    if (!bookingSelectedName || !bookingSelectedRole || !bookingSelectedAddress || !bookingSelectedMaps) return;

    if (!provider) {
        bookingSelectedName.textContent = 'No provider selected yet';
        bookingSelectedRole.textContent = 'Choose a service, then click Request Session under a provider.';
        bookingSelectedAddress.textContent = 'The selected clinic address will appear here.';
        bookingSelectedMaps.classList.add('hidden');
        bookingSelectedMaps.href = '#';
        return;
    }

    bookingSelectedName.textContent = provider.name;
    bookingSelectedRole.textContent = `${provider.role} • ${provider.service}`;
    bookingSelectedAddress.textContent = provider.address;
    bookingSelectedMaps.href = buildGoogleMapsUrl(provider.address);
    bookingSelectedMaps.classList.remove('hidden');
}

function highlightBookingService(service) {
    document.querySelectorAll('#booking-service-cards article').forEach(card => {
        const title = card.querySelector('h4');
        const isActive = title && title.textContent.trim() === service;
        card.classList.toggle('border-neon-blue', isActive);
        card.classList.toggle('shadow-[0_0_30px_rgba(0,243,255,0.18)]', isActive);
    });
}

function renderBookingProviders(service) {
    if (!bookingProviderGrid || !bookingProviderSection) return;
    const providers = getBookingProviders(service);
    const meta = BOOKING_SERVICE_META[service];

    bookingProviderTitle.textContent = meta.subtitle;
    bookingProviderSubtitle.textContent = `${meta.desc} Each request below will prefill the booking form with the selected provider and clinic.`;
    bookingProviderGrid.innerHTML = providers.map(provider => `
        <article class="glass-panel border border-white/10 p-5 rounded-[1.5rem] hover:translate-y-[-4px] transition-transform">
            <div class="flex items-start justify-between gap-3">
                <div>
                    <p class="text-xs uppercase tracking-[0.22em] text-neon-blue">${escapeHtml(provider.area)}</p>
                    <h4 class="text-xl font-bold mt-2">${escapeHtml(provider.name)}</h4>
                    <p class="text-sm text-gray-300 mt-2">${escapeHtml(provider.role)}</p>
                </div>
                <span class="rounded-full border border-white/10 px-3 py-1 text-xs text-gray-300">${escapeHtml(meta.price)}</span>
            </div>
            <p class="text-sm text-gray-400 mt-4 leading-6">${escapeHtml(provider.address)}</p>
            <div class="flex gap-3 mt-5">
                <button type="button" class="glow-btn px-4 py-2 rounded-xl flex-1" onclick="requestSessionWithProvider('${provider.id}')">Request Session</button>
                <a href="${buildGoogleMapsUrl(provider.address)}" target="_blank" rel="noopener noreferrer" class="landing-outline-btn px-4 py-2 rounded-xl text-sm flex items-center justify-center">Maps</a>
            </div>
        </article>
    `).join('');

    bookingProviderSection.classList.remove('hidden');
    highlightBookingService(service);
}

function scrollToBookingTop() {
    const bookingView = document.getElementById('view-booking');
    if (bookingView) bookingView.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function openBookingCatalogue(service) {
    if (bookingServiceInput) bookingServiceInput.value = service;
    if (bookingNeedInput) bookingNeedInput.value = BOOKING_SERVICE_META[service].need;
    renderBookingProviders(service);
    if (bookingProviderSection) bookingProviderSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function focusBookingMap(provider) {
    if (!bookingMap) return;
    const markerItem = bookingMapMarkers.find(item => item.provider.id === provider.id);
    if (!markerItem) return;
    bookingMap.setView([provider.lat, provider.lng], 12, { animate: true });
    markerItem.marker.openPopup();
}

function requestSessionWithProvider(providerId) {
    const provider = BOOKING_PROVIDERS.find(item => item.id === providerId);
    if (!provider) return;
    if (bookingServiceInput) bookingServiceInput.value = provider.service;
    if (bookingNeedInput) bookingNeedInput.value = BOOKING_SERVICE_META[provider.service].need;
    updateSelectedBookingProvider(provider);
    highlightBookingService(provider.service);
    setBookingFeedback('');
    focusBookingMap(provider);
    const panel = document.getElementById('booking-request-panel');
    if (panel) panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function initBookingMap() {
    const mapEl = document.getElementById('booking-map');
    if (!mapEl || typeof L === 'undefined') return;

    if (!bookingMap) {
        bookingMap = L.map(mapEl, { scrollWheelZoom: false }).setView([17.4286, 78.4333], 11);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '&copy; OpenStreetMap contributors'
        }).addTo(bookingMap);

        bookingMapMarkers = BOOKING_PROVIDERS.map(provider => {
            const marker = L.marker([provider.lat, provider.lng]).addTo(bookingMap);
            const mapsUrl = buildGoogleMapsUrl(provider.address);
            marker.bindPopup(`
                <div style="min-width:220px">
                    <div style="font-weight:700; margin-bottom:4px;">${provider.name}</div>
                    <div style="font-size:12px; color:#5b6475; margin-bottom:4px;">${provider.role}</div>
                    <div style="font-size:12px; margin-bottom:8px;">${provider.address}</div>
                    <a href="${mapsUrl}" target="_blank" rel="noopener noreferrer" style="color:#0ea5e9; text-decoration:none;">Open with Google Maps</a>
                </div>
            `);
            marker.on('click', () => updateSelectedBookingProvider(provider));
            return { provider, marker };
        });
    }

    setTimeout(() => {
        if (bookingMap) bookingMap.invalidateSize();
    }, 120);
}

async function loadBookingProfile() {
    if (!bookingForm) return;
    try {
        const res = await fetch('/api/profile');
        if (!res.ok) return;
        const data = await res.json();
        if (!document.getElementById('booking-name').value) {
            document.getElementById('booking-name').value = data.name || '';
        }
        if (!document.getElementById('booking-email').value) {
            document.getElementById('booking-email').value = data.email || '';
        }
    } catch (err) {
        console.error(err);
    }
    initBookingMap();
    if (!bookingProviderSection || bookingProviderSection.classList.contains('hidden')) {
        openBookingCatalogue(bookingServiceInput ? bookingServiceInput.value : 'Therapy');
    }
    if (!selectedBookingProvider) {
        updateSelectedBookingProvider(null);
    }
}

if (bookingForm) {
    bookingServiceInput.addEventListener('change', () => {
        openBookingCatalogue(bookingServiceInput.value);
        updateSelectedBookingProvider(null);
    });

    bookingForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const submitBtn = bookingForm.querySelector('button[type="submit"]');
        if (!selectedBookingProvider) {
            setBookingFeedback('Choose a provider first, then request the session.', 'error');
            if (bookingProviderSection) bookingProviderSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
            return;
        }

        const payload = {
            name: document.getElementById('booking-name').value.trim(),
            email: document.getElementById('booking-email').value.trim(),
            phone: document.getElementById('booking-phone').value.trim(),
            service_type: bookingServiceInput.value,
            support_need: bookingNeedInput.value,
            preferred_mode: document.getElementById('booking-mode').value,
            preferred_time: document.getElementById('booking-time').value.trim(),
            notes: document.getElementById('booking-notes').value.trim(),
            provider_name: selectedBookingProvider.name,
            provider_role: selectedBookingProvider.role,
            provider_address: selectedBookingProvider.address,
            provider_maps_url: buildGoogleMapsUrl(selectedBookingProvider.address),
        };

        submitBtn.disabled = true;
        submitBtn.textContent = 'Sending...';
        setBookingFeedback('');

        try {
            const res = await fetch('/api/booking', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok) {
                setBookingFeedback(data.message || 'Booking request received.', 'success');
                bookingForm.reset();
                bookingServiceInput.value = 'Therapy';
                bookingNeedInput.value = 'Stress and anxiety';
                updateSelectedBookingProvider(null);
                openBookingCatalogue('Therapy');
                await loadBookingProfile();
            } else {
                setBookingFeedback(data.error || 'Unable to submit booking request.', 'error');
            }
        } catch (err) {
            setBookingFeedback('Network error while sending booking request.', 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Request Session';
        }
    });
}


// Boot
function applyTheme(theme) {
    document.body.classList.toggle('light-theme', theme === 'light');
    const icon = document.querySelector('#theme-toggle i');
    if (icon) {
        icon.className = theme === 'light' ? 'fas fa-sun text-neon-blue' : 'fas fa-moon text-neon-blue';
    }
}

document.getElementById('theme-toggle').addEventListener('click', () => {
    const nextTheme = document.body.classList.contains('light-theme') ? 'dark' : 'light';
    localStorage.setItem('mindly-theme', nextTheme);
    applyTheme(nextTheme);
});

window.onload = () => {
    applyTheme(localStorage.getItem('mindly-theme') || 'dark');
    checkSession();
};
