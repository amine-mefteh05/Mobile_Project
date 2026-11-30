package com.unimate.adapter;

import android.content.Context;
import android.graphics.Paint;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.CheckBox;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.DiffUtil;
import androidx.recyclerview.widget.RecyclerView;

import com.unimate.R;
import com.unimate.model.Task;
import com.unimate.view.ui.Motion;
import com.unimate.view.ui.UiKit;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

public class TaskAdapter extends RecyclerView.Adapter<TaskAdapter.TaskViewHolder> {

    public interface OnTaskActionListener {
        void onTaskClick(Task task);
        void onTaskStatusChanged(Task task, boolean isDone);
        void onTaskDelete(Task task);
    }

    private final Context context;
    private List<Task> tasks;
    private final OnTaskActionListener listener;

    public TaskAdapter(Context context, List<Task> tasks, OnTaskActionListener listener) {
        this.context = context;
        this.tasks = tasks != null ? tasks : new ArrayList<>();
        this.listener = listener;
    }

    /**
     * Replaces the list with a diff, so completions, removals and re-sorts animate in place
     * (insert / remove / move) instead of the whole list snapping.
     */
    public void setTasks(List<Task> tasks) {
        final List<Task> oldList = this.tasks;
        final List<Task> newList = tasks != null ? tasks : new ArrayList<>();
        DiffUtil.DiffResult diff = DiffUtil.calculateDiff(new DiffUtil.Callback() {
            @Override public int getOldListSize() { return oldList.size(); }
            @Override public int getNewListSize() { return newList.size(); }

            @Override
            public boolean areItemsTheSame(int o, int n) {
                return oldList.get(o).getId() == newList.get(n).getId();
            }

            @Override
            public boolean areContentsTheSame(int o, int n) {
                Task a = oldList.get(o), b = newList.get(n);
                return Objects.equals(a.getTitle(), b.getTitle())
                        && Objects.equals(a.getDescription(), b.getDescription())
                        && Objects.equals(a.getDeadline(), b.getDeadline())
                        && a.getDuration() == b.getDuration()
                        && a.getPriority() == b.getPriority()
                        && a.getCategory() == b.getCategory()
                        && a.getStatus() == b.getStatus()
                        && a.isOverdue() == b.isOverdue();
            }
        });
        this.tasks = newList;
        diff.dispatchUpdatesTo(this);
    }

    @NonNull
    @Override
    public TaskViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View view = LayoutInflater.from(context).inflate(R.layout.item_task, parent, false);
        return new TaskViewHolder(view);
    }

    @Override
    public void onBindViewHolder(@NonNull TaskViewHolder holder, int position) {
        holder.bind(tasks.get(position));
    }

    @Override
    public int getItemCount() {
        return tasks.size();
    }

    class TaskViewHolder extends RecyclerView.ViewHolder {

        final View cardView, bodyView;
        final CheckBox checkBoxDone;
        final TextView textTitle, textDescription, textDeadline, textDuration;
        final TextView textPriority, textCategory;
        final ImageView iconDue;
        final ImageButton btnDelete;

        TaskViewHolder(@NonNull View itemView) {
            super(itemView);
            cardView = itemView.findViewById(R.id.cardTask);
            bodyView = itemView.findViewById(R.id.layoutTaskBody);
            checkBoxDone = itemView.findViewById(R.id.checkBoxTaskDone);
            textTitle = itemView.findViewById(R.id.textTaskTitle);
            textDescription = itemView.findViewById(R.id.textTaskDescription);
            textDeadline = itemView.findViewById(R.id.textTaskDeadline);
            textDuration = itemView.findViewById(R.id.textTaskDuration);
            textPriority = itemView.findViewById(R.id.textTaskPriority);
            textCategory = itemView.findViewById(R.id.textTaskCategory);
            iconDue = itemView.findViewById(R.id.iconTaskDue);
            btnDelete = itemView.findViewById(R.id.btnDeleteTask);
        }

        void bind(Task task) {
            boolean isDone = task.getStatus() == Task.Status.DONE;
            boolean isOverdue = !isDone && task.isOverdue();

            textTitle.setText(task.getTitle());

            if (task.getDescription() != null && !task.getDescription().trim().isEmpty()) {
                textDescription.setVisibility(View.VISIBLE);
                textDescription.setText(task.getDescription());
            } else {
                textDescription.setVisibility(View.GONE);
            }

            textDeadline.setText(isDone ? "Completed" : UiKit.relativeDue(task.getDeadline()));
            textDuration.setText(task.getDuration() + " min");

            Task.Priority priority = task.getPriority() != null ? task.getPriority() : Task.Priority.MEDIUM;
            // Priority reads as a coloured dot + word; category stays plain text. No pills.
            int priorityHue = UiKit.priorityColor(priority);
            textPriority.setText(UiKit.label(priority));
            textPriority.setTextColor(UiKit.color(context, priorityHue));
            UiKit.setLeadingIcon(textPriority, R.drawable.ic_dot, priorityHue, 8);

            textCategory.setText(task.getCategory() != null ? UiKit.label(task.getCategory()) : "General");

            // Done: quiet the row. Overdue: red due-date + badge, no heavy border.
            applyDoneStyle(isDone, false);
            // Past due reads in burnt orange: noticeable, not alarming. Red stays for "High" priority.
            int dueColor = isOverdue ? R.color.warning : R.color.text_secondary;
            textDeadline.setTextColor(UiKit.color(context, dueColor));
            iconDue.setImageTintList(UiKit.colorList(context, isOverdue ? R.color.warning : R.color.text_tertiary));

            checkBoxDone.setOnCheckedChangeListener(null);
            checkBoxDone.setChecked(isDone);
            checkBoxDone.setContentDescription((isDone ? "Mark as not done: " : "Mark as done: ") + task.getTitle());
            checkBoxDone.setOnCheckedChangeListener((buttonView, isChecked) -> {
                // Immediate, local feedback; the list re-sorts/filters a beat later.
                Motion.pop(checkBoxDone);
                applyDoneStyle(isChecked, true);
                if (listener != null) listener.onTaskStatusChanged(task, isChecked);
            });

            btnDelete.setContentDescription("Delete " + task.getTitle());
            itemView.setOnClickListener(v -> {
                if (listener != null) listener.onTaskClick(task);
            });
            btnDelete.setOnClickListener(v -> {
                if (listener != null) listener.onTaskDelete(task);
            });
        }

        /** Strike-through + quieter row for done tasks; animated when the user just toggled it. */
        void applyDoneStyle(boolean done, boolean animate) {
            if (done) {
                textTitle.setPaintFlags(textTitle.getPaintFlags() | Paint.STRIKE_THRU_TEXT_FLAG);
                textTitle.setTextColor(UiKit.color(context, R.color.text_tertiary));
            } else {
                textTitle.setPaintFlags(textTitle.getPaintFlags() & (~Paint.STRIKE_THRU_TEXT_FLAG));
                textTitle.setTextColor(UiKit.color(context, R.color.text_primary));
            }
            float alpha = done ? 0.6f : 1f;
            // Dim the body, not the row root: the list's item animator owns the root's alpha.
            if (animate) {
                Motion.fadeTo(bodyView, alpha);
            } else {
                bodyView.animate().cancel();
                bodyView.setAlpha(alpha);
            }
        }
    }
}
