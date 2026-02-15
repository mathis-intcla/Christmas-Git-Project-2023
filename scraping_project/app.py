from flask import Flask, render_template, request, jsonify, send_file, Response
from scraper import search_agents
import csv
import io

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/scrape', methods=['POST'])
def scrape():
    data = request.get_json()
    city = data.get('city')
    if not city:
        return jsonify({'error': 'City is required'}), 400

    try:
        results = search_agents(city)
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download', methods=['POST'])
def download():
    """
    Expects a JSON list of agents and returns a CSV file.
    """
    data = request.get_json()
    if not data or 'agents' not in data:
        return jsonify({'error': 'No data provided'}), 400

    agents = data['agents']

    # Create CSV in memory
    output = io.StringIO()
    if agents:
        keys = agents[0].keys()
        writer = csv.DictWriter(output, fieldnames=keys, delimiter=';')
        writer.writeheader()
        writer.writerows(agents)

    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=agents_immobilier.csv"}
    )

if __name__ == '__main__':
    app.run(debug=True, port=5000)
