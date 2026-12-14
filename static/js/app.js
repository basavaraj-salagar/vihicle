document.addEventListener('DOMContentLoaded', () => {
    // Mobile sidebar toggle & click-outside close
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('apexSidebar');
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', (e) => {
            e.stopPropagation();
            sidebar.classList.toggle('show');
        });
        document.addEventListener('click', (e) => {
            if (sidebar.classList.contains('show') && !sidebar.contains(e.target) && e.target !== sidebarToggle) {
                sidebar.classList.remove('show');
            }
        });
    }

    // Form submit loading state
    document.querySelectorAll('form[data-loading]').forEach((form) => {
        form.addEventListener('submit', () => {
            const btn = form.querySelector('button[type="submit"]');
            if (btn && !btn.disabled) {
                btn.dataset.originalText = btn.innerHTML;
                btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Processing...';
                btn.disabled = true;
            }
        });
    });

    // Password show/hide toggle buttons
    document.querySelectorAll('.toggle-password').forEach((btn) => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-target');
            const input = targetId
                ? document.getElementById(targetId)
                : btn.closest('.input-group')?.querySelector('input');
            if (!input) return;

            const isHidden = input.type === 'password';
            input.type = isHidden ? 'text' : 'password';
            btn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
            const icon = btn.querySelector('i');
            if (icon) {
                icon.classList.toggle('fa-eye', !isHidden);
                icon.classList.toggle('fa-eye-slash', isHidden);
            }
        });
    });

    // Auto-dismiss flash alerts after 6 seconds
    setTimeout(() => {
        document.querySelectorAll('.alert-auto-dismiss').forEach((alert) => {
            if (window.bootstrap && window.bootstrap.Alert) {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }
        });
    }, 6000);

    // =========================================================
    // ACCESSIBILITY CONTROLS (Text Size, Contrast, Motion, Voice)
    // =========================================================
    const htmlEl = document.documentElement;

    function applyA11ySettings() {
        const textSize = localStorage.getItem('apex_text_size') || 'normal';
        const highContrast = localStorage.getItem('apex_contrast') === '1';
        const reduceMotion = localStorage.getItem('apex_motion') === '1';
        const voiceOn = localStorage.getItem('apex_voice') === '1';

        htmlEl.classList.remove('a11y-text-large', 'a11y-text-xlarge');
        if (textSize === 'large') htmlEl.classList.add('a11y-text-large');
        if (textSize === 'xlarge') htmlEl.classList.add('a11y-text-xlarge');

        htmlEl.classList.toggle('a11y-high-contrast', highContrast);
        htmlEl.classList.toggle('a11y-reduce-motion', reduceMotion);

        document.querySelectorAll('[data-a11y-size]').forEach((btn) => {
            btn.classList.toggle('btn-a11y-active', btn.dataset.a11ySize === textSize);
        });
        const contrastBtn = document.getElementById('a11yContrastToggle');
        if (contrastBtn) {
            contrastBtn.classList.toggle('btn-a11y-active', highContrast);
            contrastBtn.setAttribute('aria-pressed', String(highContrast));
        }
        const motionBtn = document.getElementById('a11yMotionToggle');
        if (motionBtn) {
            motionBtn.classList.toggle('btn-a11y-active', reduceMotion);
            motionBtn.setAttribute('aria-pressed', String(reduceMotion));
        }
        const voiceBtn = document.getElementById('a11yVoiceToggle');
        if (voiceBtn) {
            voiceBtn.classList.toggle('btn-a11y-active', voiceOn);
            voiceBtn.setAttribute('aria-pressed', String(voiceOn));
        }
    }

    document.querySelectorAll('[data-a11y-size]').forEach((btn) => {
        btn.addEventListener('click', () => {
            localStorage.setItem('apex_text_size', btn.dataset.a11ySize);
            applyA11ySettings();
        });
    });

    const contrastBtn = document.getElementById('a11yContrastToggle');
    if (contrastBtn) {
        contrastBtn.addEventListener('click', () => {
            const next = localStorage.getItem('apex_contrast') === '1' ? '0' : '1';
            localStorage.setItem('apex_contrast', next);
            applyA11ySettings();
        });
    }

    const motionBtn = document.getElementById('a11yMotionToggle');
    if (motionBtn) {
        motionBtn.addEventListener('click', () => {
            const next = localStorage.getItem('apex_motion') === '1' ? '0' : '1';
            localStorage.setItem('apex_motion', next);
            applyA11ySettings();
        });
    }

    const resetBtn = document.getElementById('a11yResetBtn');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            localStorage.removeItem('apex_text_size');
            localStorage.removeItem('apex_contrast');
            localStorage.removeItem('apex_motion');
            localStorage.removeItem('apex_voice');
            if ('speechSynthesis' in window) window.speechSynthesis.cancel();
            applyA11ySettings();
        });
    }

    // Optional Browser Speech Synthesis Voice Guidance (No microphone recording)
    function speakText(text) {
        if (!('speechSynthesis' in window) || !text) return;
        window.speechSynthesis.cancel();
        const utt = new SpeechSynthesisUtterance(text);
        const pageLang = document.documentElement.lang || 'en';
        const voices = window.speechSynthesis.getVoices();
        if (pageLang === 'kn') {
            const knVoice = voices.find((v) => v.lang.toLowerCase().startsWith('kn'));
            if (knVoice) {
                utt.voice = knVoice;
                utt.lang = knVoice.lang;
            } else {
                utt.lang = 'en-IN';
            }
        } else {
            utt.lang = 'en-US';
        }
        utt.rate = 0.95;
        window.speechSynthesis.speak(utt);
    }

    const voiceBtn = document.getElementById('a11yVoiceToggle');
    if (voiceBtn) {
        voiceBtn.addEventListener('click', () => {
            const next = localStorage.getItem('apex_voice') === '1' ? '0' : '1';
            localStorage.setItem('apex_voice', next);
            applyA11ySettings();
            if (next === '1') {
                const msg = document.documentElement.lang === 'kn'
                    ? 'ಧ್ವನಿ ಮಾರ್ಗದರ್ಶನ ಆನ್ ಆಗಿದೆ.'
                    : 'Voice guidance is now enabled. Focus on any button or click Read Page Guide.';
                speakText(msg);
            } else if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
            }
        });
    }

    const speakPageBtn = document.getElementById('a11ySpeakPageBtn');
    if (speakPageBtn) {
        speakPageBtn.addEventListener('click', () => {
            const heading = document.querySelector('h1, h2, h3, h5')?.innerText || document.title;
            const summary = document.querySelector('main p, section p')?.innerText || '';
            speakText(`${heading}. ${summary}`);
        });
    }

    document.querySelectorAll('a.btn, button.btn, .sidebar-link').forEach((el) => {
        el.addEventListener('focus', () => {
            if (localStorage.getItem('apex_voice') === '1') {
                const label = el.getAttribute('aria-label') || el.innerText.trim();
                if (label) speakText(label);
            }
        });
    });

    applyA11ySettings();
});
