import { useState, useEffect } from 'react';
import './App.css';

function App() {
  const [userId, setUserId] = useState('user-123');
  const [tasks, setTasks] = useState([]);
  const [initiationResponse, setInitiationResponse] = useState(null);
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  // New state for polling and status
  const [workflowId, setWorkflowId] = useState(null);
  const [workflowStatus, setWorkflowStatus] = useState(null);
  const [isPolling, setIsPolling] = useState(false);

  const availableTasks = [
    'setup_utilities',
    'arrange_broadband',
    'update_council_tax',
    'find_insurance',
    'book_removals',
  ];

  const handleTaskChange = (e) => {
    const { value, checked } = e.target;
    if (checked) {
      setTasks((prevTasks) => [...prevTasks, value]);
    } else {
      setTasks((prevTasks) => prevTasks.filter((task) => task !== value));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);
    setInitiationResponse(null);
    setWorkflowId(null);
    setWorkflowStatus(null);

    const apiUrl = 'http://127.0.0.1:8000/api/v1/moves';
    try {
      const res = await fetch(apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, tasks }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Failed to start journey');

      setInitiationResponse(data);
      setWorkflowId(data.workflow_id); // Start polling
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  // useEffect for polling the status endpoint
  useEffect(() => {
    if (!workflowId) return;

    setIsPolling(true);
    const intervalId = setInterval(async () => {
      try {
        const res = await fetch(`http://127.0.0.1:8000/api/v1/moves/${workflowId}/status`);
        if (res.status === 404) {
            // Workflow might not be in the checkpointer yet, wait and retry
            console.log("Workflow not found yet, still polling...");
            return;
        }
        if (!res.ok) throw new Error('Failed to fetch status');

        const data = await res.json();
        setWorkflowStatus(data);

        // Stop polling if all requested tasks are complete
        if (data.tasks.length > 0 && data.tasks.length === data.completed_tasks.length) {
          clearInterval(intervalId);
          setIsPolling(false);
        }
      } catch (err) {
        console.error("Polling error:", err);
        setError("Failed to get workflow status.");
        clearInterval(intervalId);
        setIsPolling(false);
      }
    }, 2000); // Poll every 2 seconds

    return () => clearInterval(intervalId); // Cleanup on unmount or if workflowId changes
  }, [workflowId]);

  return (
    <>
      <h1>Just Move In</h1>
      <div className="card">
        <h2>1. Start Your Move</h2>
        <form onSubmit={handleSubmit}>
          {/* Form content is the same as before */}
          <div className="form-group">
            <label htmlFor="userId">User ID:</label>
            <input id="userId" type="text" value={userId} onChange={(e) => setUserId(e.target.value)} required />
          </div>
          <div className="form-group">
            <p>Select tasks to automate:</p>
            <div className="task-checkboxes">
              {availableTasks.map((task) => (
                <div key={task} className="checkbox-item">
                  <input type="checkbox" id={task} value={task} checked={tasks.includes(task)} onChange={handleTaskChange} />
                  <label htmlFor={task}>{task.replace(/_/g, ' ')}</label>
                </div>
              ))}
            </div>
          </div>
          <button type="submit" disabled={isLoading || isPolling}>
            {isLoading ? 'Initiating...' : 'Start Journey'}
          </button>
        </form>
      </div>

      {initiationResponse && !workflowStatus && (
        <div className="card">
          <h3>Journey Initiated!</h3>
          <p>Workflow ID: {initiationResponse.workflow_id}</p>
          <p>Waiting for first status update...</p>
        </div>
      )}

      {workflowStatus && (
        <div className="card result-card">
          <h2>2. Track Your Move</h2>
          <p><strong>Status:</strong> {isPolling ? 'In Progress...' : 'Completed'}</p>
          <p><strong>Workflow ID:</strong> {workflowStatus.workflow_id}</p>

          <h3>Progress:</h3>
          <ul className="task-list">
            {workflowStatus.tasks.map(task => (
              <li key={task} className={workflowStatus.completed_tasks.includes(task) ? 'completed' : ''}>
                {task.replace(/_/g, ' ')}
              </li>
            ))}
          </ul>

          <h3>Log:</h3>
          <div className="log-box">
            {workflowStatus.messages.map((msg, index) => (
              <p key={index} className={`log-message log-${msg[0]}`}>
                <strong>[{msg[0]}]:</strong> {typeof msg[1] === 'object' ? JSON.stringify(msg[1]) : msg[1]}
              </p>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="card error-card">
          <h3>Error</h3>
          <p>{error}</p>
        </div>
      )}
    </>
  );
}

export default App;
