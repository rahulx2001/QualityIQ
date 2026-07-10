(function () {
  var SESSION_KEY = "rootskew_session";

  function saveSession(payload) {
    // Never persist passwords. Tab-scoped session only.
    var safe = Object.assign({}, payload || {});
    delete safe.password;
    var data = Object.assign({}, safe, { loggedInAt: Date.now(), demo: true });
    try {
      sessionStorage.setItem(SESSION_KEY, JSON.stringify(data));
      localStorage.removeItem(SESSION_KEY);
    } catch (_) {
      /* ignore quota / private mode */
    }
  }

  function goToDashboard() {
    window.location.href = "dashboard/";
  }

  function showMessage(el, text, type) {
    if (!el) return;
    el.textContent = text;
    el.className = "auth-message is-visible auth-message--" + type;
  }

  function hideMessage(el) {
    if (!el) return;
    el.className = "auth-message";
    el.textContent = "";
  }

  window.RootSkewAuth = {
    saveSession: saveSession,
    goToDashboard: goToDashboard,
    showMessage: showMessage,
    hideMessage: hideMessage,
  };

  document.addEventListener("DOMContentLoaded", function () {
    var googleBtn = document.getElementById("google-auth-btn");
    if (googleBtn) {
      googleBtn.addEventListener("click", function () {
        var message = document.getElementById("auth-message");
        hideMessage(message);

        var mode = googleBtn.getAttribute("data-auth-mode") || "login";
        var payload = {
          email: "demo.user@example.com",
          name: "Demo User",
          provider: "demo-google",
        };

        if (mode === "signup") {
          payload.plan = "starter";
          payload.company = "Demo Company";
        }

        showMessage(
          message,
          "Demo mode: no real Google sign-in. Opening the product preview…",
          "success"
        );
        saveSession(payload);
        setTimeout(goToDashboard, 450);
      });
    }

    var loginForm = document.getElementById("login-form");
    if (loginForm) {
      loginForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var message = document.getElementById("auth-message");
        hideMessage(message);

        var email = loginForm.email.value.trim();
        var password = loginForm.password.value;

        if (!email || !password) {
          showMessage(message, "Enter your email and password to continue.", "error");
          return;
        }

        showMessage(
          message,
          "Demo mode: credentials are not verified. Opening the product preview…",
          "success"
        );
        saveSession({
          email: email,
          name: email.split("@")[0],
        });
        setTimeout(goToDashboard, 450);
      });
    }

    var signupForm = document.getElementById("signup-form");
    if (signupForm) {
      signupForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var message = document.getElementById("auth-message");
        hideMessage(message);

        var name = signupForm.name.value.trim();
        var email = signupForm.email.value.trim();
        var company = signupForm.company.value.trim();
        var password = signupForm.password.value;

        if (!name || !email || !company || password.length < 6) {
          showMessage(
            message,
            "Fill in all fields. Password must be at least 6 characters.",
            "error"
          );
          return;
        }

        showMessage(
          message,
          "Demo mode: no account is created. Opening the product preview…",
          "success"
        );
        saveSession({
          email: email,
          name: name,
          company: company,
          plan: "starter",
        });
        setTimeout(goToDashboard, 450);
      });
    }

    var demoForm = document.getElementById("demo-form");
    if (demoForm) {
      demoForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var message = document.getElementById("auth-message");
        hideMessage(message);

        var name = demoForm.name.value.trim();
        var email = demoForm.email.value.trim();
        var company = demoForm.company.value.trim();

        if (!name || !email || !company) {
          showMessage(message, "Please complete the required fields.", "error");
          return;
        }

        // Tab-scoped only — not permanent localStorage.
        try {
          var key = "rootskew_demo_requests";
          var prev = JSON.parse(sessionStorage.getItem(key) || "[]");
          prev.push({
            name: name,
            email: email,
            company: company,
            team: (demoForm.team && demoForm.team.value) || "",
            notes: (demoForm.notes && demoForm.notes.value) || "",
            at: new Date().toISOString(),
          });
          sessionStorage.setItem(key, JSON.stringify(prev.slice(-20)));
          localStorage.removeItem(key);
        } catch (_) {
          /* ignore */
        }

        var panel = document.getElementById("demo-panel");
        var success = document.getElementById("demo-success");
        if (panel && success) {
          panel.hidden = true;
          success.hidden = false;
        } else {
          showMessage(
            message,
            "Thanks — request saved for this browser tab only. Email rahulsinghx2001@gmail.com for a real walkthrough.",
            "success"
          );
        }
      });
    }
  });
})();
