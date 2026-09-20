import { onBeforeUnmount, ref, type DeepReadonly, type Ref } from "vue";

interface PollingResult {
  start: () => void;
  stop: () => void;
  active: Readonly<Ref<boolean>>;
}

export function usePolling(
  callback: () => Promise<boolean>,
  interval = 3000
): PollingResult {
  let timer: number | undefined = undefined;

  const active = ref(false);

  const stop = () => {
    active.value = false;

    if (timer !== undefined) {
      window.clearInterval(timer);
      timer = undefined;
    }
  };

  const tick = async () => {
    const finished = await callback();

    if (finished) {
      stop();
      return;
    }

    if (timer === undefined) {
      timer = window.setInterval(tick, interval);
    }
  };

  const start = () => {
    if (timer !== undefined) {
      return;
    }

    void tick();
  };

  onBeforeUnmount(stop);

  return { start, stop, active: active as unknown as DeepReadonly<Ref<boolean>> };
}