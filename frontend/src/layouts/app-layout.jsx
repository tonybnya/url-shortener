import { Outlet } from "react-router-dom";

import { Footer } from "./footer";
import { Header } from "./header";

const AppLayout = () => {
  return (
    <div id="top" className="flex min-h-screen flex-col bg-white font-sans text-black">
      <Header />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
};

export default AppLayout;
