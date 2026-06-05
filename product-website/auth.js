(function () {
  var SESSION_KEY = 'qualityiq_session';

  function saveSession(payload) {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(payload));
    localStorage.setItem(SESSION_KEY, JSON.stringify(payload));
  }

  function goToDashboard() {
    window.location.href = 'dashboard/';
  }

  function showMessage(el, text, type) {
    if (!el) return;
    el.textContent = text;
    el.className = 'auth-message is-visible auth-message--' + type;
  }

  function hideMessage(el) {
    if (!el) return;
    el.className = 'auth-message';
    el.textContent = '';
  }

  window.QualityIQAuth = {
    saveSession: saveSession,
    goToDashboard: goToDashboard,
    showMessage: showMessage,
    hideMessage: hideMessage
  };

  document.addEventListener('DOMContentLoaded', function () {
    var googleBtn = document.getElementById('google-auth-btn');
    if (googleBtn) {
      googleBtn.addEventListener('click', function () {
        var message = document.getElementById('auth-message');
        hideMessage(message);

        var mode = googleBtn.getAttribute('data-auth-mode') || 'login';
        var payload = {
          email: 'google.user@gmail.com',
          name: 'Google User',
          provider: 'google',
          loggedInAt: Date.now()
        };

        if (mode === 'signup') {
          payload.plan = 'starter';
          payload.company = 'My Business';
        }

        saveSession(payload);
        goToDashboard();
      });
    }

    var loginForm = document.getElementById('login-form');
    if (loginForm) {
      loginForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var message = document.getElementById('auth-message');
        hideMessage(message);

        var email = loginForm.email.value.trim();
        var password = loginForm.password.value;

        if (!email || !password) {
          showMessage(message, 'Enter your email and password to continue.', 'error');
          return;
        }

        saveSession({
          email: email,
          name: email.split('@')[0],
          loggedInAt: Date.now()
        });
        goToDashboard();
      });
    }

    var signupForm = document.getElementById('signup-form');
    if (signupForm) {
      signupForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var message = document.getElementById('auth-message');
        hideMessage(message);

        var name = signupForm.name.value.trim();
        var email = signupForm.email.value.trim();
        var company = signupForm.company.value.trim();
        var password = signupForm.password.value;

        if (!name || !email || !company || password.length < 6) {
          showMessage(message, 'Fill in all fields. Password must be at least 6 characters.', 'error');
          return;
        }

        saveSession({
          email: email,
          name: name,
          company: company,
          plan: 'starter',
          loggedInAt: Date.now()
        });
        goToDashboard();
      });
    }

    var demoForm = document.getElementById('demo-form');
    if (demoForm) {
      demoForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var message = document.getElementById('auth-message');
        hideMessage(message);

        var name = demoForm.name.value.trim();
        var email = demoForm.email.value.trim();
        var company = demoForm.company.value.trim();

        if (!name || !email || !company) {
          showMessage(message, 'Please complete the required fields.', 'error');
          return;
        }

        var panel = document.getElementById('demo-panel');
        var success = document.getElementById('demo-success');
        if (panel && success) {
          panel.hidden = true;
          success.hidden = false;
        } else {
          showMessage(message, 'Thanks — we will reach out within one business day.', 'success');
        }
      });
    }
  });
})();
