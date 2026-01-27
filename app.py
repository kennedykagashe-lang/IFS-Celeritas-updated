# app.py

from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# --- Mock Data Structure for Engagement Details with Milestone Sign-offs ---
def get_engagement_data(title, id, client, preparer_signoff, reviewer_signoff):
    """Generates a structured dictionary for a single engagement."""
    
    # Combined phases and their progress/milestone data
    phases_data = {
        "Planning": {"percentage": 100, "tasks": 0, "milestone": {"preparer_signoff": preparer_signoff.get("Planning"), "reviewer_signoff": reviewer_signoff.get("Planning")}},
        "Scope & Strategy": {"percentage": 20, "tasks": 56, "milestone": {"preparer_signoff": preparer_signoff.get("Scope & Strategy"), "reviewer_signoff": reviewer_signoff.get("Scope & Strategy")}},
        "Execution": {"percentage": 65 if id == "AUD-2024-1001" else 100, "tasks": 70 if id == "AUD-2024-1001" else 0, "milestone": {"preparer_signoff": preparer_signoff.get("Execution"), "reviewer_signoff": reviewer_signoff.get("Execution")}},
        "Reporting": {"percentage": 15 if id == "AUD-2024-1001" else 100, "tasks": 61 if id == "AUD-2024-1001" else 0, "milestone": {"preparer_signoff": preparer_signoff.get("Reporting"), "reviewer_signoff": reviewer_signoff.get("Reporting")}},
    }
    
    return {
        "client_name": client,
        "engagement_title": title,
        "engagement_id": id,
        "status": "In Progress" if id == "AUD-2024-1001" else "Completed",
        "phases": phases_data,
        "review_notes": 15 if id == "AUD-2024-1001" else 2,
        "team_contact": {"name": "Senior Associate Jane Doe", "email": "jane.doe@ifs-celeritas.com"},
        "feed": [
            {"time": "5m ago", "message": "Partner review complete on Scope & Strategy.", "type": "Review"},
            {"time": "1h ago", "message": "Preparer completed Working Paper 1.1.0 (Audit).", "type": "Workpaper"},
            {"time": "1d ago", "message": "Client uploaded Tax ID document.", "type": "Document"},
            {"time": "2d ago", "message": "Management Rep Letter Draft uploaded for client review.", "type": "Milestone"}
        ]
    }

# Mock data for the current user's primary engagement
my_engagement_data = get_engagement_data(
    title="2024 Annual Financial Statement Audit",
    id="AUD-2024-1001",
    client="Acme Corp Ltd.",
    preparer_signoff={
        "Planning": "2024-01-15",
        "Scope & Strategy": "2024-02-28",
        "Execution": "N/A",
        "Reporting": "N/A"
    },
    reviewer_signoff={
        "Planning": "2024-01-16",
        "Scope & Strategy": "2024-03-01",
        "Execution": "N/A",
        "Reporting": "N/A"
    }
)

# Mock data for another engagement (for the 'All Engagement Summary' tab)
other_engagement_data = get_engagement_data(
    title="Q4 2023 Tax Provision and Filing",
    id="TAX-2023-550",
    client="Acme Corp Ltd.", # Same client for simplicity
    preparer_signoff={
        "Planning": "2023-10-01",
        "Scope & Strategy": "2023-10-10",
        "Execution": "2023-11-20",
        "Reporting": "2023-12-15"
    },
    reviewer_signoff={
        "Planning": "2023-10-02",
        "Scope & Strategy": "2023-10-12",
        "Execution": "2023-11-21",
        "Reporting": "2023-12-16"
    }
)

all_engagements_list = [my_engagement_data, other_engagement_data]


@app.route('/')
def portal_landing():
    """Renders the client portal landing page with simulated engagement data."""
    return render_template(
        'portal_landing.html', 
        my_engagement=my_engagement_data,
        all_engagements=all_engagements_list,
        current_client_name=my_engagement_data['client_name']
    )

if __name__ == '__main__':
    # To run the app: pip install Flask, then python app.py
    app.run(debug=True)


# NOTE: The dashboard for client portal access data structure 
# for brevity here but would still exist in a complete application.

@app.route('/', methods=['GET', 'POST'])
def login_page():
    """Renders the login page."""
    if request.method == 'POST':
        # In a real application, you would perform authentication (e.g., JWT-based) here.
        # This is a placeholder for single-step email submission for Next button.
        email = request.form.get('email_address')
        
        # Simulate moving to the next step (e.g., password/MFA or directly to dashboard)
        print(f"Login attempt for: {email}")
        
        # For this example, we'll redirect to a placeholder success page or the dashboard route
        # For now, let's redirect back to the login page (or you can create a new route like /dashboard)
        return redirect(url_for('login_page')) 
        
    return render_template('login_page.html')

if __name__ == '__main__':
    # Run the application
    app.run(debug=True)