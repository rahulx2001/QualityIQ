"use client";
import { useEffect, useRef, useState } from "react";
import { User, Lock, ArrowRight } from "lucide-react";

const vertexSmokeySource = `
  attribute vec4 a_position;
  void main() {
    gl_Position = a_position;
  }
`;

const fragmentSmokeySource = `
precision mediump float;

uniform vec2 iResolution;
uniform float iTime;
uniform vec2 iMouse;
uniform vec3 u_color;

void mainImage(out vec4 fragColor, in vec2 fragCoord){
    vec2 uv = fragCoord / iResolution;
    vec2 centeredUV = (2.0 * fragCoord - iResolution.xy) / min(iResolution.x, iResolution.y);

    float time = iTime * 0.5;

    vec2 mouse = iMouse / iResolution;
    vec2 rippleCenter = 2.0 * mouse - 1.0;

    vec2 distortion = centeredUV;
    for (float i = 1.0; i < 8.0; i++) {
        distortion.x += 0.5 / i * cos(i * 2.0 * distortion.y + time + rippleCenter.x * 3.1415);
        distortion.y += 0.5 / i * cos(i * 2.0 * distortion.x + time + rippleCenter.y * 3.1415);
    }

    float wave = abs(sin(distortion.x + distortion.y + time));
    float glow = smoothstep(0.9, 0.2, wave);

    fragColor = vec4(u_color * glow, 1.0);
}

void main() {
    mainImage(gl_FragColor, gl_FragCoord.xy);
}
`;

const blurClassMap = {
  none: "backdrop-blur-none",
  sm: "backdrop-blur-sm",
  md: "backdrop-blur-md",
  lg: "backdrop-blur-lg",
  xl: "backdrop-blur-xl",
  "2xl": "backdrop-blur-2xl",
  "3xl": "backdrop-blur-3xl",
};

export function SmokeyBackground({
  backdropBlurAmount = "sm",
  color = "#0075ff", // Bright glowing navy blue to match Vision UI style
  className = "",
}) {
  const canvasRef = useRef(null);
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });
  const [isHovering, setIsHovering] = useState(false);

  const hexToRgb = (hex) => {
    const r = parseInt(hex.substring(1, 3), 16) / 255;
    const g = parseInt(hex.substring(3, 5), 16) / 255;
    const b = parseInt(hex.substring(5, 7), 16) / 255;
    return [r, g, b];
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const gl = canvas.getContext("webgl");
    if (!gl) {
      console.error("WebGL not supported");
      return;
    }

    const compileShader = (type, source) => {
      const shader = gl.createShader(type);
      if (!shader) return null;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        console.error("Shader compilation error:", gl.getShaderInfoLog(shader));
        gl.deleteShader(shader);
        return null;
      }
      return shader;
    };

    const vertexShader = compileShader(gl.VERTEX_SHADER, vertexSmokeySource);
    const fragmentShader = compileShader(
      gl.FRAGMENT_SHADER,
      fragmentSmokeySource,
    );
    if (!vertexShader || !fragmentShader) return;

    const program = gl.createProgram();
    if (!program) return;
    gl.attachShader(program, vertexShader);
    gl.attachShader(program, fragmentShader);
    gl.linkProgram(program);

    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      console.error("Program linking error:", gl.getProgramInfoLog(program));
      return;
    }

    gl.useProgram(program);

    const positionBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, positionBuffer);
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]),
      gl.STATIC_DRAW,
    );

    const positionLocation = gl.getAttribLocation(program, "a_position");
    gl.enableVertexAttribArray(positionLocation);
    gl.vertexAttribPointer(positionLocation, 2, gl.FLOAT, false, 0, 0);

    const iResolutionLocation = gl.getUniformLocation(program, "iResolution");
    const iTimeLocation = gl.getUniformLocation(program, "iTime");
    const iMouseLocation = gl.getUniformLocation(program, "iMouse");
    const uColorLocation = gl.getUniformLocation(program, "u_color");

    let startTime = Date.now();
    const [r, g, b] = hexToRgb(color);
    gl.uniform3f(uColorLocation, r, g, b);

    const render = () => {
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      canvas.width = width;
      canvas.height = height;
      gl.viewport(0, 0, width, height);

      const currentTime = (Date.now() - startTime) / 1000;

      gl.uniform2f(iResolutionLocation, width, height);
      gl.uniform1f(iTimeLocation, currentTime);
      gl.uniform2f(
        iMouseLocation,
        isHovering ? mousePosition.x : width / 2,
        isHovering ? height - mousePosition.y : height / 2,
      );

      gl.drawArrays(gl.TRIANGLES, 0, 6);
      requestAnimationFrame(render);
    };

    const handleMouseMove = (event) => {
      const rect = canvas.getBoundingClientRect();
      setMousePosition({
        x: event.clientX - rect.left,
        y: event.clientY - rect.top,
      });
    };
    const handleMouseEnter = () => setIsHovering(true);
    const handleMouseLeave = () => setIsHovering(false);

    canvas.addEventListener("mousemove", handleMouseMove);
    canvas.addEventListener("mouseenter", handleMouseEnter);
    canvas.addEventListener("mouseleave", handleMouseLeave);

    render();

    return () => {
      canvas.removeEventListener("mousemove", handleMouseMove);
      canvas.removeEventListener("mouseenter", handleMouseEnter);
      canvas.removeEventListener("mouseleave", handleMouseLeave);
    };
  }, [isHovering, mousePosition, color]);

  const finalBlurClass = blurClassMap[backdropBlurAmount] || blurClassMap["sm"];

  return (
    <div
      className={className}
      style={{
        position: "absolute",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        width: "100%",
        height: "100%",
        overflow: "hidden",
        zIndex: 0,
      }}
    >
      <canvas
        ref={canvasRef}
        style={{ width: "100%", height: "100%", display: "block" }}
      />
      <div
        className={finalBlurClass}
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          pointerEvents: "none",
          background: "rgba(6,11,40,0.45)",
        }}
      ></div>
    </div>
  );
}

export function LoginForm({
  onLoginSuccess,
  title = "Welcome Back",
  subtitle = "Sign in to continue",
  signupHref = "#",
  signupLabel = "Don't have an account?",
  signupLinkText = "Sign Up",
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const completeLogin = (e) => {
    if (e?.preventDefault) e.preventDefault();
    if (!email.trim() || !password) return;
    onLoginSuccess?.({
      email: email.trim(),
      name: email.trim().split("@")[0],
    });
  };

  return (
    <div
      className="login-card-glass"
      style={{ width: "100%", maxWidth: "380px", padding: "36px", zIndex: 10 }}
    >
      <div className="text-center" style={{ marginBottom: "28px" }}>
        <h2
          className="text-white"
          style={{ fontSize: "28px", fontWeight: "800", marginBottom: "8px" }}
        >
          {title}
        </h2>
        <p className="text-secondary" style={{ fontSize: "13px" }}>
          {subtitle}
        </p>
      </div>
      <form className="space-y-8" onSubmit={completeLogin}>
        {/* Email Input with Animated Label */}
        <div className="floating-group">
          <input
            type="email"
            id="floating_email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="floating-input"
            placeholder=" "
            required
          />
          <label htmlFor="floating_email" className="floating-label">
            <User size={16} />
            Email Address
          </label>
        </div>

        {/* Password Input with Animated Label */}
        <div className="floating-group">
          <input
            type="password"
            id="floating_password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="floating-input"
            placeholder=" "
            required
          />
          <label htmlFor="floating_password" className="floating-label">
            <Lock size={16} />
            Password
          </label>
        </div>

        <div
          className="flex items-center justify-between"
          style={{
            display: "flex",
            justifyContent: "space-between",
            marginBottom: "20px",
          }}
        >
          <a
            href="#"
            className="text-xs text-gray-300 hover:text-white transition"
            style={{ color: "rgba(255,255,255,0.6)", fontSize: "12px" }}
          >
            Forgot Password?
          </a>
        </div>

        <button
          type="submit"
          className="group w-full flex items-center justify-center py-3 px-4 bg-blue-600 hover:bg-blue-700 rounded-lg text-white font-semibold focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-900 focus:ring-blue-500 transition-all duration-300"
          style={{
            width: "100%",
            padding: "12px",
            background: "var(--vui-blue)",
            borderRadius: "12px",
            color: "#fff",
            fontWeight: "700",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "8px",
            boxShadow: "0 4px 12px var(--vui-blue-glow)",
            border: "none",
            fontSize: "14px",
            transition: "all 150ms ease",
          }}
        >
          Sign In
          <ArrowRight className="ml-2 h-5 w-5 transform group-hover:translate-x-1 transition-transform" />
        </button>

        {/* Divider */}
        <div
          className="relative flex py-2 items-center"
          style={{ display: "flex", alignItems: "center", margin: "20px 0" }}
        >
          <div
            className="flex-grow border-t"
            style={{
              flexGrow: 1,
              borderTop: "1px solid rgba(255,255,255,0.1)",
            }}
          ></div>
          <span
            className="flex-shrink mx-4 text-xs"
            style={{
              margin: "0 16px",
              color: "rgba(255,255,255,0.4)",
              fontSize: "11px",
              fontWeight: "700",
            }}
          >
            OR CONTINUE WITH
          </span>
          <div
            className="flex-grow border-t"
            style={{
              flexGrow: 1,
              borderTop: "1px solid rgba(255,255,255,0.1)",
            }}
          ></div>
        </div>

        {/* Google Login Button */}
        <button
          type="button"
          onClick={completeLogin}
          className="w-full flex items-center justify-center py-2.5 px-4 bg-white/90 hover:bg-white rounded-lg text-gray-700 font-semibold focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-900 focus:ring-blue-500 transition-all duration-300"
          style={{
            width: "100%",
            padding: "10px",
            background: "rgba(255, 255, 255, 0.9)",
            borderRadius: "12px",
            color: "#1a1a1a",
            fontWeight: "700",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "8px",
            border: "none",
            fontSize: "13px",
            transition: "all 150ms ease",
          }}
        >
          <svg
            className="w-5 h-5 mr-2"
            viewBox="0 0 48 48"
            style={{ width: "18px", height: "18px" }}
          >
            <path
              fill="#FFC107"
              d="M43.611 20.083H42V20H24v8h11.303c-1.649 4.657-6.08 8-11.303 8c-6.627 0-12-5.373-12-12s5.373-12 12-12c3.059 0 5.842 1.154 7.961 3.039L38.802 8.841C34.553 4.806 29.613 2.5 24 2.5C11.983 2.5 2.5 11.983 2.5 24s9.483 21.5 21.5 21.5S45.5 36.017 45.5 24c0-1.538-.135-3.022-.389-4.417z"
            ></path>
            <path
              fill="#FF3D00"
              d="M6.306 14.691l6.571 4.819C14.655 15.108 18.961 12.5 24 12.5c3.059 0 5.842 1.154 7.961 3.039l5.839-5.841C34.553 4.806 29.613 2.5 24 2.5C16.318 2.5 9.642 6.723 6.306 14.691z"
            ></path>
            <path
              fill="#4CAF50"
              d="M24 45.5c5.613 0 10.553-2.306 14.802-6.341l-5.839-5.841C30.842 35.846 27.059 38 24 38c-5.039 0-9.345-2.608-11.124-6.481l-6.571 4.819C9.642 41.277 16.318 45.5 24 45.5z"
            ></path>
            <path
              fill="#1976D2"
              d="M43.611 20.083H42V20H24v8h11.303c-.792 2.237-2.231 4.166-4.087 5.571l5.839 5.841C44.196 35.123 45.5 29.837 45.5 24c0-1.538-.135-3.022-.389-4.417z"
            ></path>
          </svg>
          Sign in with Google
        </button>
      </form>
      <p
        className="text-center text-xs"
        style={{
          marginTop: "20px",
          color: "rgba(255,255,255,0.5)",
          fontSize: "12px",
          textAlign: "center",
        }}
      >
        {signupLabel}{" "}
        <a
          href={signupHref}
          className="font-semibold text-blue-400 hover:text-blue-300 transition"
          style={{ color: "var(--vui-blue)", fontWeight: "700" }}
        >
          {signupLinkText}
        </a>
      </p>
    </div>
  );
}
