import { createRouter, createWebHistory } from "vue-router";
import Home from "../views/Home.vue";
import Result from "../views/Result.vue";
import Login from "@/views/Login.vue";
import Register from "@/views/Register.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", component: Home },
    { path: "/result", component: Result },
    { path: "/login", component: Login },
    { path: "/register", component: Register },
  ]
});

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("token");

  if (to.path !== "/login" && to.path !== "/register" && !token) {
    next("/login");
  } else {
    next();
  }
});

export default router;