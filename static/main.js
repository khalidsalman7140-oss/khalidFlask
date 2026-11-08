// static/js/main.js - ربط الواجهة الأمامية مع Flask Backend

// ===== دالة الاشتراك - ربط مع Flask =====
async function handleSubscribe() {
    const name = document.getElementById('subName').value.trim();
    const email = document.getElementById('subEmail').value.trim();
    const phone = document.getElementById('subPhone').value.trim();
    const country = document.getElementById('subCountry').value || 'غير محدد';
    const plan = document.getElementById('subPlan').value;

    if (!name || !email || !phone) {
        showToast('الرجاء ملء جميع الحقول المطلوبة', 'error');
        return;
    }

    // إرسال إلى Flask Backend
    const result = await fetch('/api/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, phone, country, plan })
    }).then(r => r.json());

    if (result.success) {
        showToast('🎉 ' + result.message);
        // فتح واتساب
        const waUrl = 'https://wa.me/967783701365?text=' +
            encodeURIComponent('🔔 اشتراك جديد\n👤 ' + name + '\n📧 ' + email + '\n📱 ' + phone + '\n🌍 ' + country);
        setTimeout(() => window.open(waUrl, '_blank'), 1000);
        closeModal('subscribeModal');
        // إعادة تحميل الكورسات
        loadCoursesFromServer();
    } else {
        showToast(result.message, 'error');
    }
}

// ===== تسجيل دخول الإدارة =====
async function checkAdmin() {
    const code = document.getElementById('adminCode').value;
    const response = await fetch('/api/admin/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code })
    });
    const result = await response.json();
    if (result.success) {
        closeModal('adminLoginModal');
        showToast('🔐 مرحباً بك في لوحة الإدارة');
        window.location.href = '/admin';
    } else {
        showToast(result.message, 'error');
    }
}

// ===== تحميل الكورسات من الخادم =====
async function loadCoursesFromServer() {
    try {
        const response = await fetch('/api/courses');
        const courses = await response.json();
        const grid = document.getElementById('coursesGrid');
        if (!grid) return;

        grid.innerHTML = courses.map((c, idx) => `
            <div class="course-card" data-aos="fade-up" data-aos-delay="${idx*100}">
                <div class="course-card-header">
                    <div class="course-icon">${c.icon}</div>
                    <span class="course-free-badge ${c.is_free ? 'free' : 'locked'}">
                        ${c.is_free ? '🎁 مجاني' : '🔒 للمشتركين'}
                    </span>
                </div>
                <div class="course-card-body">
                    <h3 class="course-title">${c.title}</h3>
                    <p class="course-desc">${c.description}</p>
                    <div class="course-footer">
                        <button onclick="openCourseEpisodes(${c.id})" class="btn btn-primary btn-sm" style="flex:1">
                            <i class="fas fa-play"></i> عرض الحلقات
                        </button>
                    </div>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error('خطأ في تحميل الكورسات:', e);
    }
}

// ===== تحميل التعليقات من الخادم =====
async function loadCommentsFromServer() {
    try {
        const response = await fetch('/api/comments');
        const comments = await response.json();
        const container = document.getElementById('commentsList');
        if (!container) return;

        container.innerHTML = comments.map(c => `
            <div class="comment-item glass-card">
                <div class="comment-header">
                    <div class="comment-avatar">${c.name.charAt(0)}</div>
                    <div><div class="comment-author">${c.name}</div><div class="comment-time">${c.created_at}</div></div>
                </div>
                <p class="comment-text">${c.message}</p>
            </div>
        `).join('');
    } catch (e) {
        console.error('خطأ في تحميل التعليقات:', e);
    }
}

// ===== إضافة تعليق عبر الخادم =====
async function addComment() {
    const name = document.getElementById('commentName').value.trim() || 'زائر';
    const email = document.getElementById('commentEmail').value.trim() || '';
    const msg = document.getElementById('commentInput').value.trim();
    if (!msg) { showToast('الرجاء كتابة تعليق', 'error'); return; }

    const result = await fetch('/api/comments', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, message: msg })
    }).then(r => r.json());

    if (result.success) {
        showToast('تم إضافة تعليقك بنجاح! 💬');
        document.getElementById('commentInput').value = '';
        loadCommentsFromServer();
    }
}

// ===== تشغيل عند تحميل الصفحة =====
document.addEventListener('DOMContentLoaded', () => {
    loadCoursesFromServer();
    loadCommentsFromServer();
});