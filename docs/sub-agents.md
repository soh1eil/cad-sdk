# Several agents on one project

One lead and a few workers can build one project at the same time. The platform keeps them apart with
**work sessions** and **parts**.

## The pattern
1. **The lead prepares.** Create the project, set the shared parameters and decide the parts and how they
   meet (which dimensions they share, where the origin of each is).
2. **Each worker** calls `start_work` with its own `worker` name and `part`, sends its `session_id` with
   every change, prefixes its feature ids, builds only its part from the shared parameters, and calls
   `finish_work`.
3. **The lead checks the whole**: `get_project`, `measure`, `render_view`.

## What we saw when we tried it
- Changes to different parts go through side by side.
- Changing another worker's feature is refused with `part_owned`; `force: true` overrides it, so agree on
  that with the other worker first.
- Claiming a part that is taken is refused with `part_taken`.
- `undo` in a session takes back that session's own change, and is refused if someone else has since
  changed the same feature.
- A finished session cannot be used again; call `start_work` again.

## The person watching
While sessions are open the person cannot edit, and can stop the agents. According to the platform's
guide, calls then fail with `stopped_by_user`: stop and tell the person. We have not tried the stop
ourselves. A session also ends by itself 90 seconds after its last call.

## From code
[`examples/sub_agents.py`](../examples/sub_agents.py) and
[`typescript/examples/sub-agents.ts`](../typescript/examples/sub-agents.ts) run two workers in parallel.

```python
with client.start_work(project.id, worker="gears", part="gear train") as session:
    session.add_features({"id": "gears_sun", "type": "gear", "module": 2, "teeth": 18, "width": 10})
```
Changes made with `client.apply_changes` belong to no session; use the session's methods while it is open.

## A prompt for the lead
```
Build this with two sub-agents. First set the shared parameters and describe the parts and how they meet.
Give each sub-agent one part: it must call start_work with its own worker and part, pass session_id on every
change, prefix its feature ids, and call finish_work. Then check the whole yourself.
```

<div dir="rtl">

## خلاصه به فارسی
سرپرست پروژه را می‌سازد، پارامترهای مشترک و مرز قطعه‌ها را تعیین می‌کند. هر دستیار با `start_work` نام خودش و قطعهٔ خودش را می‌گیرد، در هر تغییر `session_id` را می‌فرستد، فقط قطعهٔ خودش را می‌سازد و آخر کار `finish_work` را صدا می‌زند. سرپرست کل مدل را بررسی می‌کند. تا وقتی دستیارها کار می‌کنند، شخص نمی‌تواند ویرایش کند ولی می‌تواند آن‌ها را متوقف کند (خودِ توقف را ما آزمایش نکرده‌ایم).

</div>
