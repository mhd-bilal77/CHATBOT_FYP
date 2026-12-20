import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import axios from "axios";
import "./AuthForm.css";
import robotImage from "../assets/robot.png";

const LoginForm = () => {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    email: "",
    password: "",
  });

  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState({});

  const BACKEND_URL = `${process.env.REACT_APP_API_URL || "http://127.0.0.1:8000/api"}/login/`;

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData({
      ...formData,
      [name]: value,
    });

    if (errors[name]) {
      setErrors({
        ...errors,
        [name]: "",
      });
    }
  };

  const validateForm = () => {
    let newErrors = {};

    if (!formData.email.trim()) {
      newErrors.email = "Email is required";
    }

    if (!formData.password.trim()) {
      newErrors.password = "Password is required";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!validateForm()) return;

    try {
      const response = await axios.post(
        BACKEND_URL,
        {
          email: formData.email,
          password: formData.password,
        },
      );

      console.log("Login success:", response.data);

      const { token, role, user_id, name, email, class_name } = response.data;

      // Save for session; the token is sent with every request (services/api.js)
      localStorage.setItem("authToken", token);
      localStorage.setItem("userRole", role);
      localStorage.setItem("userId", user_id);
      localStorage.setItem("userName", name || "");
      localStorage.setItem("userEmail", email || "");
      localStorage.setItem("userClass", class_name || "");

      // Redirect based on role
      if (role === "Admin") {
        navigate("/admin-dashboard");
      } else {
        navigate("/student-dashboard");
      }
    } catch (error) {
      const msg =
        error.response?.data?.error ||
        "Login failed. Please check your email and password.";

      alert(msg);
      console.error("Login error:", error.response?.data || error);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-left">
        <div className="logo">PP</div>
        <div className="auth-content">
          <h1>Welcome Back</h1>
          <p>Sign in to continue your learning journey</p>
        </div>
        <div className="dots-indicator">
          <span className="dot"></span>
          <span className="dot active"></span>
          <span className="dot"></span>
        </div>
      </div>

      <div className="auth-right">
        <div className="form-container">
          <img src={robotImage} alt="Robot" className="robot-image" />

          <div className="back-to-website">
            <a href="/" className="back-link">Back to website →</a>
          </div>

          <div className="form-header">
            <h2>Sign in to your account</h2>
            <p>
              Don't have an account?
              <Link to="/signup" className="switch-btn"> Sign Up here </Link>
            </p>
          </div>

          <form onSubmit={handleSubmit} className="auth-form">

            <div className="input-group">
              <input
                type="email"
                name="email"
                placeholder="Email"
                value={formData.email}
                onChange={handleChange}
                className={errors.email ? "error" : ""}
                required
              />
              {errors.email && (
                <span className="error-message">{errors.email}</span>
              )}
            </div>

            <div className="input-group">
              <input
                type={showPassword ? "text" : "password"}
                name="password"
                placeholder="Enter your password"
                value={formData.password}
                onChange={handleChange}
                className={errors.password ? "error" : ""}
                required
              />
              <span
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? "🙈" : "👁️"}
              </span>
              {errors.password && (
                <span className="error-message">{errors.password}</span>
              )}
            </div>

            <button type="submit" className="submit-btn">
              Login
            </button>

          </form>
        </div>
      </div>
    </div>
  );
};

export default LoginForm;
