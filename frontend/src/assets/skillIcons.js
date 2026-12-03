import cssIcon from "./skill-icons/css.svg";
import dockerIcon from "./skill-icons/docker.svg";
import figmaIcon from "./skill-icons/figma.svg";
import gitIcon from "./skill-icons/git.svg";
import htmlIcon from "./skill-icons/html5.svg";
import javascriptIcon from "./skill-icons/javascript.svg";
import miroIcon from "./skill-icons/miro.svg";
import postgresqlIcon from "./skill-icons/postgresql.svg";
import pythonIcon from "./skill-icons/python.svg";
import reactIcon from "./skill-icons/react.svg";
import typescriptIcon from "./skill-icons/typescript.svg";

const skillIcons = {
  "ux-исследования": figmaIcon,
  "фасилитация интервью": miroIcon,
  react: reactIcon,
  javascript: javascriptIcon,
  typescript: typescriptIcon,
  python: pythonIcon,
  figma: figmaIcon,
  postgresql: postgresqlIcon,
  docker: dockerIcon,
  git: gitIcon,
  html: htmlIcon,
  html5: htmlIcon,
  css: cssIcon,
  css3: cssIcon,
  miro: miroIcon,
};

export function getSkillIcon(skillName) {
  return skillIcons[String(skillName || "").trim().toLocaleLowerCase("ru-RU")] || null;
}
