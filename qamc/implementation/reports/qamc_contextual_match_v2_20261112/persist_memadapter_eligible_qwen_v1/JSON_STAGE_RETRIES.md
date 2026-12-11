# Author JSON retry handling

The shared gateway classifies a completed stream with finish_reason=length as a failed receipt. For intermediate JSON this consumes one of the author's existing schema attempts. Complete the remaining attempts after the first pass, on length-truncated intermediate stages only. Use the same original bindings for all existing attempts, retain first-pass outcomes and report how many deployments used this recovery. The shared terminal-answer and judge contracts stay in effect.
