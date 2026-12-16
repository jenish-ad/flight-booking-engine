import Navbar from "../components/layout/navbar";
import Hero from "../components/home/hero";
import IntroMotion from "../components/home/intro-motion";

export default function Home() {
  return (
    <IntroMotion>
      <Navbar overlay />
      <main>
        <Hero />
      </main>
    </IntroMotion>
  );
}
