
# This script sets the electricity price scales
import os
import sys
import time

def auto_load_excel_patch():
    # Give the application time to initialize
    time.sleep(10)
    
    try:
        # Import the necessary modules
        from bokeh.io import curdoc
        from bokeh.models import CustomJS
        
        # Define a JavaScript function to set the widget values
        js_code = '''
        console.log("Setting electricity price scales...");
        try {
            // Set the electricity price scale
            widgets["Electricity price"]["scale"].value = 3.0;
            console.log("Electricity price scale set to 3.0");
            
            // Set the sale electricity price scale
            widgets["Sale Electricity price"]["scale"].value = 3.0;
            console.log("Sale electricity price scale set to 3.0");
        } catch(err) {
            console.error("Error setting electricity price scales:", err);
        }
        '''
        
        # Add the JavaScript to execute when the document is ready
        callback = CustomJS(code=js_code)
        curdoc().js_on_event('document_ready', callback)
        
        print("Successfully registered price scale settings")
    except Exception as e:
        print(f"Error setting up electricity price scales: {e}")

# Call the function
auto_load_excel_patch()
