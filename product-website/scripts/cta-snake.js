/**
 * CTA Snake — stateful grid game for the final CTA section.
 *
 * Motion reference (measured from Screen Recording 2026-06-30):
 * - Source: 3420×708 @ 60fps, duration ≈ 10.93s
 * - Purple cells ≈ 56–58px at source resolution (scale with board)
 * - Movement is discrete one-cell steps (hard grid snap)
 * - Connected polyomino body + light lavender food square
 * - Right half of dark CTA frame is the playfield
 *
 * Layout reference: existing RootSkew CTA (heading, proof, buttons preserved).
 */
(function () {
  "use strict";

  // ── Measured / tuned constants ──────────────────────────────────────
  // Tick: discrete cell steps; ~6–7 steps/s matches the continuous morph
  // pace in the mid-recording (connected snake body reconfiguring).
  var GAME_TICK_MS = 160;
  var FOOD_PULSE_MS = 1150; // matches existing .snake-food-pulse CSS
  var GAME_OVER_HOLD_MS = 900; // brief freeze before overlay feels intentional
  var SCORE_INCREMENT = 1;
  var INITIAL_LENGTH = 4;
  var MIN_COLS = 10;
  var MIN_ROWS = 6;
  var TARGET_CELL = 36; // px at typical laptop CTA width
  var MAX_CELL = 48;
  var MIN_CELL = 22;

  var DIRS = {
    UP: { x: 0, y: -1, name: "UP" },
    DOWN: { x: 0, y: 1, name: "DOWN" },
    LEFT: { x: -1, y: 0, name: "LEFT" },
    RIGHT: { x: 1, y: 0, name: "RIGHT" },
  };
  var OPPOSITE = { UP: "DOWN", DOWN: "UP", LEFT: "RIGHT", RIGHT: "LEFT" };

  function $(sel, root) {
    return (root || document).querySelector(sel);
  }

  function keyOf(p) {
    return p.x + "," + p.y;
  }

  function equal(a, b) {
    return a.x === b.x && a.y === b.y;
  }

  function CtaSnake(root) {
    this.root = root;
    this.boardEl = $(".cta-snake-board", root);
    this.scoreEl = $(".cta-snake-score__value", root);
    this.overlayEl = $(".cta-snake-overlay", root);
    this.replayBtn = $(".cta-snake-replay", root);

    this.cols = 0;
    this.rows = 0;
    this.cell = TARGET_CELL;
    this.snake = [];
    this.dir = DIRS.RIGHT;
    this.queued = null;
    this.food = null;
    this.score = 0;
    this.status = "idle"; // idle | playing | game-over
    this.raf = 0;
    this.lastTs = 0;
    this.acc = 0;
    this.visible = false;
    this.pageVisible = !document.hidden;
    this.autoPlay = true;
    this.userControlUntil = 0;
    this.ro = null;
    this.io = null;

    this._onKey = this.onKey.bind(this);
    this._onVis = this.onPageVis.bind(this);
    this._tick = this.frame.bind(this);
    this._pointer = this.onPointer.bind(this);
    this.touchStart = null;

    this.bindUi();
    this.measure();
    this.resetGame(false);
    this.observe();
  }

  CtaSnake.prototype.bindUi = function () {
    var self = this;
    if (this.replayBtn) {
      this.replayBtn.addEventListener("click", function (e) {
        e.preventDefault();
        self.restart();
      });
    }
    this.boardEl.addEventListener("pointerdown", this._pointer);
    this.boardEl.addEventListener(
      "touchstart",
      function (e) {
        if (e.touches && e.touches[0]) {
          self.touchStart = { x: e.touches[0].clientX, y: e.touches[0].clientY };
        }
      },
      { passive: true }
    );
    this.boardEl.addEventListener(
      "touchend",
      function (e) {
        if (!self.touchStart || !e.changedTouches || !e.changedTouches[0]) return;
        var dx = e.changedTouches[0].clientX - self.touchStart.x;
        var dy = e.changedTouches[0].clientY - self.touchStart.y;
        self.touchStart = null;
        if (Math.abs(dx) < 24 && Math.abs(dy) < 24) return;
        if (Math.abs(dx) > Math.abs(dy)) {
          self.queueDir(dx > 0 ? "RIGHT" : "LEFT");
        } else {
          self.queueDir(dy > 0 ? "DOWN" : "UP");
        }
        self.userControlUntil = performance.now() + 8000;
      },
      { passive: true }
    );
  };

  CtaSnake.prototype.observe = function () {
    var self = this;
    this.io = new IntersectionObserver(
      function (entries) {
        var e = entries[0];
        var nowVisible = !!(e && e.isIntersecting && e.intersectionRatio >= 0.35);
        if (nowVisible && !self.visible) {
          self.visible = true;
          if (self.status === "idle" || self.status === "playing") {
            self.startLoop();
            if (self.status === "idle") self.status = "playing";
          }
        } else if (!nowVisible && self.visible) {
          self.visible = false;
          self.stopLoop();
        }
      },
      { threshold: [0, 0.35, 0.6] }
    );
    this.io.observe(this.root);

    this.ro = new ResizeObserver(function () {
      self.measure();
      self.clampState();
      self.render();
    });
    this.ro.observe(this.boardEl);

    document.addEventListener("visibilitychange", this._onVis);
    window.addEventListener("keydown", this._onKey);
  };

  CtaSnake.prototype.destroy = function () {
    this.stopLoop();
    if (this.io) this.io.disconnect();
    if (this.ro) this.ro.disconnect();
    document.removeEventListener("visibilitychange", this._onVis);
    window.removeEventListener("keydown", this._onKey);
  };

  CtaSnake.prototype.onPageVis = function () {
    this.pageVisible = !document.hidden;
    if (this.pageVisible && this.visible && this.status === "playing") {
      this.startLoop();
    } else if (!this.pageVisible) {
      this.stopLoop();
    }
  };

  CtaSnake.prototype.onKey = function (e) {
    var map = {
      ArrowUp: "UP",
      ArrowDown: "DOWN",
      ArrowLeft: "LEFT",
      ArrowRight: "RIGHT",
      w: "UP",
      W: "UP",
      s: "DOWN",
      S: "DOWN",
      a: "LEFT",
      A: "LEFT",
      d: "RIGHT",
      D: "RIGHT",
    };
    if (e.key === "Enter" || e.key === " ") {
      if (this.status === "game-over") {
        e.preventDefault();
        this.restart();
      }
      return;
    }
    var d = map[e.key];
    if (!d) return;
    // Only capture when CTA in view so we don't steal page scroll keys always
    if (!this.visible) return;
    e.preventDefault();
    this.queueDir(d);
    this.userControlUntil = performance.now() + 8000;
    if (this.status === "idle") {
      this.status = "playing";
      this.startLoop();
    }
  };

  CtaSnake.prototype.onPointer = function () {
    if (this.status === "game-over") return;
    if (this.status === "idle") {
      this.status = "playing";
      this.startLoop();
    }
  };

  CtaSnake.prototype.queueDir = function (name) {
    if (OPPOSITE[name] === this.dir.name) return;
    if (this.queued && OPPOSITE[name] === this.queued.name) return;
    this.queued = DIRS[name];
  };

  CtaSnake.prototype.measure = function () {
    var rect = this.boardEl.getBoundingClientRect();
    var w = Math.max(1, Math.floor(rect.width));
    var h = Math.max(1, Math.floor(rect.height));
    var cell = Math.min(MAX_CELL, Math.max(MIN_CELL, Math.floor(Math.min(w / MIN_COLS, h / MIN_ROWS))));
    // Prefer near TARGET_CELL when space allows
    if (w / TARGET_CELL >= MIN_COLS && h / TARGET_CELL >= MIN_ROWS) {
      cell = Math.min(MAX_CELL, TARGET_CELL);
    }
    var cols = Math.max(MIN_COLS, Math.floor(w / cell));
    var rows = Math.max(MIN_ROWS, Math.floor(h / cell));
    // Recenter grid by using full board with CSS grid auto placement via absolute cells
    this.cell = cell;
    this.cols = cols;
    this.rows = rows;
    this.boardEl.style.setProperty("--snake-cell", cell + "px");
    this.boardEl.style.setProperty("--snake-cols", String(cols));
    this.boardEl.style.setProperty("--snake-rows", String(rows));
  };

  CtaSnake.prototype.clampState = function () {
    if (!this.snake.length) return;
    // If grid shrank under snake, hard reset to stay valid
    var out = this.snake.some(
      function (p) {
        return p.x < 0 || p.y < 0 || p.x >= this.cols || p.y >= this.rows;
      }.bind(this)
    );
    if (out || (this.food && (this.food.x >= this.cols || this.food.y >= this.rows))) {
      this.resetGame(this.status === "playing");
    }
  };

  CtaSnake.prototype.resetGame = function (autoStart) {
    var midY = Math.floor(this.rows / 2);
    var startX = Math.max(2, Math.floor(this.cols * 0.35));
    this.snake = [];
    for (var i = INITIAL_LENGTH - 1; i >= 0; i--) {
      this.snake.push({ x: startX - i, y: midY });
    }
    this.dir = DIRS.RIGHT;
    this.queued = null;
    this.score = 0;
    this.placeFood();
    this.status = autoStart ? "playing" : "idle";
    this.acc = 0;
    this.hideOverlay();
    this.render();
    this.syncScore();
  };

  CtaSnake.prototype.restart = function () {
    this.resetGame(true);
    if (this.visible && this.pageVisible) this.startLoop();
  };

  CtaSnake.prototype.placeFood = function () {
    var occupied = {};
    for (var i = 0; i < this.snake.length; i++) occupied[keyOf(this.snake[i])] = true;
    var free = [];
    for (var y = 0; y < this.rows; y++) {
      for (var x = 0; x < this.cols; x++) {
        var p = { x: x, y: y };
        if (!occupied[keyOf(p)]) free.push(p);
      }
    }
    if (!free.length) {
      this.food = null;
      return;
    }
    // Bias food toward right half like the recording (playfield right side focus)
    var rightish = free.filter(function (p) {
      return p.x >= Math.floor(this.cols * 0.35);
    }, this);
    var pool = rightish.length ? rightish : free;
    this.food = pool[Math.floor(Math.random() * pool.length)];
  };

  CtaSnake.prototype.startLoop = function () {
    if (this.raf) return;
    this.lastTs = 0;
    this.acc = 0;
    this.raf = requestAnimationFrame(this._tick);
  };

  CtaSnake.prototype.stopLoop = function () {
    if (this.raf) cancelAnimationFrame(this.raf);
    this.raf = 0;
  };

  CtaSnake.prototype.frame = function (ts) {
    this.raf = requestAnimationFrame(this._tick);
    if (!this.visible || !this.pageVisible) return;
    if (this.status !== "playing") return;
    if (!this.lastTs) {
      this.lastTs = ts;
      return;
    }
    var dt = ts - this.lastTs;
    this.lastTs = ts;
    // Cap huge tabs resumes
    if (dt > 250) dt = 250;
    this.acc += dt;
    while (this.acc >= GAME_TICK_MS && this.status === "playing") {
      this.acc -= GAME_TICK_MS;
      this.step();
    }
  };

  CtaSnake.prototype.step = function () {
    if (this.queued && OPPOSITE[this.queued.name] !== this.dir.name) {
      this.dir = this.queued;
    }
    this.queued = null;

    // Light auto-play when user not steering (matches recording: self-running demo)
    if (this.autoPlay && performance.now() > this.userControlUntil) {
      this.autoSteer();
    }

    var head = this.snake[this.snake.length - 1];
    var next = { x: head.x + this.dir.x, y: head.y + this.dir.y };

    // Wall collision
    if (next.x < 0 || next.y < 0 || next.x >= this.cols || next.y >= this.rows) {
      this.gameOver();
      return;
    }
    // Self collision (ignore tail cell that will vacate unless growing)
    var grow = this.food && equal(next, this.food);
    for (var i = grow ? 0 : 1; i < this.snake.length; i++) {
      if (equal(this.snake[i], next)) {
        this.gameOver();
        return;
      }
    }

    this.snake.push(next);
    if (grow) {
      this.score += SCORE_INCREMENT;
      this.syncScore();
      this.placeFood();
      this.boardEl.classList.add("cta-snake-board--ate");
      var self = this;
      setTimeout(function () {
        self.boardEl.classList.remove("cta-snake-board--ate");
      }, 380);
    } else {
      this.snake.shift();
    }
    this.render();
  };

  /** Greedy auto-steer toward food; avoid immediate death. */
  CtaSnake.prototype.autoSteer = function () {
    if (!this.food) return;
    var head = this.snake[this.snake.length - 1];
    var options = [this.dir.name];
    ["UP", "DOWN", "LEFT", "RIGHT"].forEach(function (n) {
      if (n !== this.dir.name && OPPOSITE[n] !== this.dir.name) options.push(n);
    }, this);

    var occupied = {};
    for (var i = 1; i < this.snake.length; i++) occupied[keyOf(this.snake[i])] = true;

    var best = null;
    var bestScore = Infinity;
    for (var o = 0; o < options.length; o++) {
      var d = DIRS[options[o]];
      var nx = head.x + d.x;
      var ny = head.y + d.y;
      if (nx < 0 || ny < 0 || nx >= this.cols || ny >= this.rows) continue;
      if (occupied[nx + "," + ny]) continue;
      var dist = Math.abs(this.food.x - nx) + Math.abs(this.food.y - ny);
      // small noise so path isn't a single boring line
      dist += Math.random() * 0.15;
      if (dist < bestScore) {
        bestScore = dist;
        best = d;
      }
    }
    if (best) this.dir = best;
  };

  CtaSnake.prototype.gameOver = function () {
    var self = this;
    this.status = "game-over";
    this.stopLoop();
    this.render();
    setTimeout(function () {
      self.showOverlay();
    }, GAME_OVER_HOLD_MS);
  };

  CtaSnake.prototype.showOverlay = function () {
    if (!this.overlayEl) return;
    this.overlayEl.hidden = false;
    this.overlayEl.classList.add("is-visible");
  };

  CtaSnake.prototype.hideOverlay = function () {
    if (!this.overlayEl) return;
    this.overlayEl.hidden = true;
    this.overlayEl.classList.remove("is-visible");
  };

  CtaSnake.prototype.syncScore = function () {
    if (this.scoreEl) this.scoreEl.textContent = String(this.score);
  };

  CtaSnake.prototype.render = function () {
    var board = this.boardEl;
    // Clear dynamic nodes only
    var old = board.querySelectorAll(".snake-cube, .snake-food");
    for (var i = 0; i < old.length; i++) old[i].remove();

    var cell = this.cell;
    var frag = document.createDocumentFragment();

    // Food first (under head if overlap — shouldn't)
    if (this.food) {
      var food = document.createElement("span");
      food.className = "snake-food";
      food.style.width = cell + "px";
      food.style.height = cell + "px";
      food.style.transform =
        "translate(" + this.food.x * cell + "px," + this.food.y * cell + "px)";
      frag.appendChild(food);
    }

    for (var s = 0; s < this.snake.length; s++) {
      var p = this.snake[s];
      var isHead = s === this.snake.length - 1;
      var el = document.createElement("span");
      var variant = s % 4;
      el.className =
        "snake-cube snake-cube--v" +
        variant +
        (isHead ? " snake-cube--head" : " snake-cube--seg");
      el.style.width = cell + "px";
      el.style.height = cell + "px";
      el.style.transform = "translate(" + p.x * cell + "px," + p.y * cell + "px)";
      frag.appendChild(el);
    }

    board.appendChild(frag);
  };

  function boot() {
    var root = document.getElementById("cta-snake");
    if (!root) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      root.classList.add("cta-snake--static");
      return;
    }
    // eslint-disable-next-line no-new
    new CtaSnake(root);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
