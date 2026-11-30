package com.unimate.intelligence;

import com.unimate.dto.PlanProposal;
import com.unimate.dto.Suggestion;
import com.unimate.dto.WeeklySummary;
import com.unimate.model.Event;
import com.unimate.model.Expense;
import com.unimate.model.StudyPlace;
import com.unimate.model.Task;

import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.Locale;
import java.util.List;

public class RecommendationEngine {

    /**
     * Algorithm: What should I do now?
     * Analyzes day window, current event, free time slot, and pending tasks.
     * Returns a clear Suggestion with explanation.
     */
    public static Suggestion whatNow(List<Task> pendingTasks, List<Event> todayEvents,
                                     String currentTimeStr, String dayStartStr, String dayEndStr,
                                     StudyPlace recommendedPlace) {
        try {
            LocalTime now = (currentTimeStr != null && !currentTimeStr.isEmpty()) ?
                    LocalTime.parse(currentTimeStr) : LocalTime.now();
            LocalTime dayStart = LocalTime.parse(dayStartStr != null ? dayStartStr : "08:00");
            LocalTime dayEnd = LocalTime.parse(dayEndStr != null ? dayEndStr : "20:00");

            // Check 1: Outside study day window
            if (now.isBefore(dayStart) || !now.isBefore(dayEnd)) {
                boolean beforeStart = now.isBefore(dayStart);
                return new Suggestion(
                        beforeStart ? "Your study day starts at " + dayStart : "Your study day is over",
                        beforeStart ? "Nothing to start yet." : "Anything left can wait until tomorrow.",
                        "Based on the study hours set in Profile (" + dayStart + "–" + dayEnd + ").",
                        0,
                        null,
                        null
                );
            }

            // Check 2: Active event right now
            if (todayEvents != null) {
                for (Event event : todayEvents) {
                    try {
                        LocalTime eStart = LocalTime.parse(event.getStartTime());
                        LocalTime eEnd = LocalTime.parse(event.getEndTime());
                        if ((now.equals(eStart) || now.isAfter(eStart)) && now.isBefore(eEnd)) {
                            String where = event.getLocation() != null && !event.getLocation().trim().isEmpty()
                                    ? " in " + event.getLocation() : "";
                            return new Suggestion(
                                    event.getTitle(),
                                    capitalize(event.getType().name().toLowerCase()) + where + ", until " + event.getEndTime() + ".",
                                    "It's on your planner right now.",
                                    0,
                                    null,
                                    null
                            );
                        }
                    } catch (Exception ignored) {
                    }
                }
            }

            // Check 3: Calculate remaining free slot from 'now' to next event or dayEnd
            LocalTime nextEventTime = dayEnd;
            Event nextEvent = null;
            if (todayEvents != null) {
                for (Event event : todayEvents) {
                    try {
                        LocalTime eStart = LocalTime.parse(event.getStartTime());
                        if (eStart.isAfter(now) && eStart.isBefore(nextEventTime)) {
                            nextEventTime = eStart;
                            nextEvent = event;
                        }
                    } catch (Exception ignored) {
                    }
                }
            }

            int freeSlotMinutes = (nextEventTime.getHour() * 60 + nextEventTime.getMinute()) -
                    (now.getHour() * 60 + now.getMinute());
            freeSlotMinutes = Math.max(0, freeSlotMinutes);

            // Check 4: Pending tasks available
            List<Task> sortedTasks = TaskPrioritizer.sortTasksByPriority(pendingTasks);
            Task bestTask = null;

            if (sortedTasks != null && !sortedTasks.isEmpty()) {
                for (Task t : sortedTasks) {
                    if (t.getStatus() == Task.Status.PENDING) {
                        bestTask = t; // Top priority task
                        break;
                    }
                }
            }

            if (bestTask != null) {
                // Plain facts a student cares about: why this task, and how long they have.
                String priority = bestTask.getPriority() != null
                        ? capitalize(bestTask.getPriority().name().toLowerCase()) + " priority" : "Next on your list";
                String freeUntil = nextEvent != null
                        ? "You're free until " + nextEvent.getTitle() + " at " + nextEventTime + "."
                        : "You're free until " + nextEventTime + ".";
                String reason = priority + ", " + dueText(bestTask.getDeadline()) + ". " + freeUntil;

                StudyPlace placeForSuggestion = (freeSlotMinutes >= 60) ? recommendedPlace : null;

                return new Suggestion(
                        bestTask.getTitle(),
                        "About " + durationText(bestTask.getDuration()) + " of work.",
                        reason,
                        freeSlotMinutes,
                        bestTask,
                        placeForSuggestion
                );
            }

            // Check 5: No pending tasks
            return new Suggestion(
                    "Nothing on your list",
                    "Add a task when something comes up and this card will pick what to do next.",
                    "",
                    freeSlotMinutes,
                    null,
                    recommendedPlace
            );

        } catch (Exception e) {
            return new Suggestion(
                    "Couldn't read today's schedule",
                    "Your tasks are all still in the Tasks tab.",
                    "",
                    30,
                    null,
                    null
            );
        }
    }

    private static String capitalize(String s) {
        return s == null || s.isEmpty() ? "" : Character.toUpperCase(s.charAt(0)) + s.substring(1);
    }

    /** "1 h 30", "45 min", "2 h". */
    static String durationText(int minutes) {
        if (minutes < 60) return minutes + " min";
        int h = minutes / 60, m = minutes % 60;
        return m == 0 ? h + " h" : h + " h " + m;
    }

    /** "due today", "due Wed 2 Dec", "was due 6 days ago". */
    static String dueText(String isoDate) {
        try {
            LocalDate due = LocalDate.parse(isoDate.trim());
            long days = ChronoUnit.DAYS.between(LocalDate.now(), due);
            if (days < -1) return "was due " + (-days) + " days ago";
            if (days == -1) return "was due yesterday";
            if (days == 0) return "due today";
            if (days == 1) return "due tomorrow";
            return "due " + due.format(DateTimeFormatter.ofPattern("EEE d MMM", Locale.ENGLISH));
        } catch (Exception e) {
            return "no deadline set";
        }
    }

    public static PlanProposal planWeek(List<Task> pendingTasks, List<Event> existingEvents,
                                        String dayStart, String dayEnd) {
        return ScheduleOptimizer.planWeek(pendingTasks, existingEvents, dayStart, dayEnd);
    }

    public static WeeklySummary weeklySummary(List<Task> tasks, List<Event> events, List<Expense> expenses) {
        return ProductivityAnalyzer.generateWeeklySummary(tasks, events, expenses);
    }
}
