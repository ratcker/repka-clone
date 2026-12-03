import logo from "../../assets/logo.svg";
import "./logo.css";

export default function Logo({ size = 32, className = "" }) {
  return (
    <img
      src={logo}
      alt=""
      width={size}
      height={size}
      className={`logo ${className}`.trim()}
    />
  );
}
