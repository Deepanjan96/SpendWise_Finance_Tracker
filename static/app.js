// Theme persistence
const htmlEl = document.documentElement;
const applyTheme = (t) => {
    htmlEl.setAttribute('data-bs-theme', t);
    localStorage.setItem('sw_theme', t);
    document.querySelectorAll('.theme-toggle-btn').forEach(b => {
        b.innerHTML = t === 'dark' ? '<i class="bi bi-sun-fill text-warning"></i>' : '<i class="bi bi-moon-stars-fill"></i>';
    });
};
applyTheme(localStorage.getItem('sw_theme') || 'dark');
document.querySelectorAll('.theme-toggle-btn').forEach(b => {
    b.addEventListener('click', () => applyTheme(htmlEl.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark'));
});

// Auto-dismiss floating toasts
setTimeout(() => {
    document.querySelectorAll('.toast.show').forEach(el => bootstrap.Toast.getOrCreateInstance(el).hide());
}, 4000);

// Global Slide-In Add Entry Drawer logic
const dateInp = document.getElementById('expenseDate');
if (dateInp) {
    dateInp.value = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().split('T')[0];

    const typeExp = document.getElementById('typeExp');
    const typeInc = document.getElementById('typeInc');
    const presetBar = document.getElementById('presetBar');
    const categoryCol = document.getElementById('categoryCol');
    const modeCol = document.getElementById('modeCol');
    const recLabel = document.getElementById('recLabel');
    const saveBtn = document.getElementById('saveEntryBtn');
    const titleInput = document.getElementById('expenseTitle');
    const amountInput = document.getElementById('expenseAmount');
    const categorySelect = document.getElementById('expenseCategory');
    const autoBadge = document.getElementById('autoBadge');

    function syncDrawerMode() {
        const isInc = typeInc.checked;
        presetBar.classList.toggle('d-none', isInc);
        categoryCol.classList.toggle('d-none', isInc);
        modeCol.className = isInc ? 'col-12' : 'col-6';
        titleInput.placeholder = isInc ? 'e.g., Stipend, Salary, Freelance' : 'e.g., Swiggy, Uber, Jio Bill';
        recLabel.textContent = isInc ? 'Mark as Recurring Income' : 'Mark as Recurring Bill';
        saveBtn.textContent = isInc ? 'Save Income' : 'Save Expense';
        saveBtn.className = isInc ? 'btn btn-success w-100 py-2 rounded-3 fw-semibold' : 'btn btn-accent w-100 py-2 rounded-3 fw-semibold';
        if (isInc) autoBadge.classList.add('d-none');
    }
    typeExp.addEventListener('change', syncDrawerMode);
    typeInc.addEventListener('change', syncDrawerMode);

    const keywords = {
        'Food': ['food','swiggy','zomato','lunch','dinner','breakfast','chai','tea','coffee','cafe','pizza','burger','biryani','grocery','blinkit','zepto','milk','snacks','restaurant'],
        'Travel': ['uber','ola','rapido','auto','bus','metro','train','irctc','flight','petrol','diesel','fuel','cab','taxi','ticket','toll','parking'],
        'Bills': ['bill','electricity','water','gas','wifi','broadband','jio','airtel','vi','recharge','rent','emi','insurance','mobile','dth'],
        'Entertainment': ['netflix','prime','hotstar','spotify','movie','cinema','pvr','inox','game','concert','bookmyshow','youtube','outing'],
        'Shopping': ['amazon','flipkart','myntra','meesho','shoes','shirt','clothes','mall','electronics','headphones'],
        'Health': ['medicine','pharmacy','doctor','hospital','clinic','apollo','1mg','gym','fitness','lab','test']
    };

    function autoTag() {
        if (typeInc.checked) return;
        const txt = titleInput.value.toLowerCase();
        let hit = false;
        for (const [cat, words] of Object.entries(keywords)) {
            if (words.some(w => txt.includes(w))) {
                categorySelect.value = cat;
                autoBadge.classList.remove('d-none');
                hit = true;
                break;
            }
        }
        if (!hit) autoBadge.classList.add('d-none');
    }
    titleInput.addEventListener('input', autoTag);

    document.querySelectorAll('.preset-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            typeExp.checked = true;
            syncDrawerMode();
            titleInput.value = btn.dataset.title;
            amountInput.value = btn.dataset.amount;
            categorySelect.value = btn.dataset.cat;
        });
    });

    const voiceBtn = document.getElementById('voiceBtn');
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SR) {
        const rec = new SR();
        rec.lang = 'en-IN';
        voiceBtn.addEventListener('click', () => {
            voiceBtn.innerHTML = '<i class="bi bi-mic-fill text-danger"></i> ...';
            rec.start();
        });
        rec.onresult = (e) => {
            const tr = e.results[0][0].transcript;
            const m = tr.match(/\d+(\.\d+)?/);
            if (m) amountInput.value = m[0];
            titleInput.value = tr.replace(/\d+(\.\d+)?/g, '').replace(/\b(rupees|rs|for|spent|on)\b/gi, '').trim() || tr;
            autoTag();
            voiceBtn.innerHTML = '<i class="bi bi-mic-fill me-1"></i>Voice';
        };
        rec.onerror = () => { voiceBtn.innerHTML = '<i class="bi bi-mic-fill me-1"></i>Voice'; };
    } else {
        voiceBtn.style.display = 'none';
    }
}
