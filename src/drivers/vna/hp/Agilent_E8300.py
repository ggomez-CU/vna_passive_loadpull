''' Driver for Rhode & Schwarz ZVA

Manual (Requires login and R&S approval): https://scdn.rohde-schwarz.com/ur/pws/dl_downloads/dl_common_library/dl_manuals/gb_1/z/zva_2/ZVA_ZVB_ZVT_OperatingManual_en_33.pdf
'''
from drivers.base import *

class Agilent_E8300(Driver):

	def __init__(self, address:str):
		super().__init__(address, expected_idn="Agilent Technologies,E8361C")
		self.trace_dict = {}
		
	def set_freq_start(self, f_Hz:float, channel:int=1):
		self.write(f"SENS{channel}:FREQ:STAR {f_Hz}")

	def get_freq_start(self, channel:int=1):
		return float(self.query(f"SENS{channel}:FREQ:STAR?"))
	
	def set_freq_end(self, f_Hz:float, channel:int=1):
		self.write(f"SENS{channel}:FREQ:STOP {f_Hz}")

	def get_freq_end(self, channel:int=1):
		return float(self.query(f"SENS{channel}:FREQ:STOP?"))

	def set_freq_cw(self, f_Hz:float, channel:int=1):
		self.write(f"SENS{channel}:FREQ:CW {f_Hz}")

	def get_freq_cw(self, channel:int=1):
		return float(self.query(f"SENS{channel}:FREQ:CW?"))
	
	def set_power(self, p_dBm:float, channel:int=1, port:int=1):
		self.write(f"SOUR{channel}:POW{port}:LEV:IMM:AMPL {p_dBm}")

	def get_power(self, channel:int=1, port:int=1):
		return float(self.query(f"SOUR{channel}:POW{port}:LEV:IMM:AMPL?"))

	def power_off(self, channel:int=1, port:int=1):
		self.write(f"SOUR{channel}:POW{port}:MODE OFF")

	def power_on(self, channel:int=1, port:int=1):
		self.write(f"SOUR{channel}:POW{port}:MODE ON")
	
	def set_num_points(self, points:int, channel:int=1):
		self.write(f"SENS{channel}:SWEEP:POIN {points}")

	def get_num_points(self, channel:int=1):
		return int(self.query(f"SENS{channel}:SWEEP:POIN?"))
	
	def set_res_bandwidth(self, rbw_Hz:float, channel:int=1):
		self.write(f"SENS{channel}:BAND:RES {rbw_Hz}")

	def get_res_bandwidth(self, channel:int=1):
		return float(self.query(f"SENS{channel}:BAND:RES?"))
	
	def set_rf_enable(self, enable:bool):
		self.write(f"OUTP:STAT {bool_to_ONFOFF(enable)}")

	def get_rf_enable(self):
		return str_to_bool(self.query(f"OUTP:STAT?"))
	
	def clear_traces(self):
		self.write(f"CALC:PAR:DEL:ALL")
	
	def send_update_display(self):
		self.write(f"SYSTEM:DISPLAY:UPDATE ONCE")
	
	def get_trace_data_raw(self, trace:int, channel:int=1):
		'''
		Channel Data:
			* x: X data list (float)
			* y: Y data list (float)
			* x_units: Units of x-axis
			* y_units: UNits of y-axis
		'''
		
		# print(f"Binary transfer not implemented. Defaulting to slower ASCII.")
		self.write(f"CALCULATE{channel}:PAR:MNUM {trace}")
		self.write(f"CALCULATE{channel}:FORMAT REAL")
		real_data = self.query(f"CALC{channel}:DATA? FDATA")
		self.write(f"CALCULATE{channel}:FORMAT IMAG")
		imag_data = self.query(f"CALC{channel}:DATA? FDATA")

		try:
			real_tokens = real_data.split(",")
			imag_tokens = imag_data.split(",")
			return np.array([complex(float(re), float(im)) for re, im in zip(real_tokens, imag_tokens)])
		except:
			print("wrong")
		
		# # Get frequency range
		# f0 = self.get_freq_start()
		# fe = self.get_freq_end()
		# fnum = self.get_num_points()
		# freqs_Hz = list(np.linspace(f0, fe, fnum))
		
		# return {'x': freqs_Hz, 'y': trace, 'x_units': 'Hz', 'y_units': 'Reflection (complex), unitless'}

	def add_trace(self,channel:int,tracename:str,trace_meas:str)
		try:
			self.write(f"CALC{channel}:PARameter:DEFine '{tracename}', {trace_meas}")
		self.add2dict(tracename)
		self.write(f"DISP:WIND:TRAC{len(self.trace_dict)}:FEED '{tracename}'")
		self.query("*OPC")
		
	
	def add2dict(self, tracename:str):
		self.trace_dict[tracename] = len(self.trace_dict) + 1

	def init_loadpull(self, channel = '1'):
		
		self.clear_traces()
		self.add_trace(channel,'input_awave_trace','r1, 1')
		self.add_trace(channel,'output_awave_trace','r2, 1')
		self.add_trace(channel,'input_bwave_trace','a, 1')
		self.add_trace(channel,'output_bwave_trace','b, 1')
		self.add_trace(channel,'s11','S11, 1')
		self.write("INIT:CONT ON")

	def get_loadpull_data(self, channel = '1'):
		'''
		Determines Channel and Trace data as defined above. Can be overwritten. Channel must contain power and enriched wave call.
		'''
		self.write("INIT:CONT OFF")	
		temp = {'input_awave': self.get_trace_data('input_awave_trace', channel), 
				'output_awave': self.get_trace_data('output_awave_trace', channel), 
				'input_bwave': self.get_trace_data('input_bwave_trace', channel), 
				'output_bwave': self.get_trace_data('output_bwave_trace', channel)}
		self.write("INIT:CONT ON")
		return temp

	def data2list(self, channel, type:str):
		self.write(f"CALCULATE{channel}:FORMAT {type}")
		data = self.query(f"CALC{channel}:DATA? FDATA")
		return list(map(float,data.replace("\n", "").split(",")))
		

	def get_trace_data(self, tracename:str, channel = 1):

		self.write("CALC" + str(channel) + ":PAR:SEL '" + tracename + "'")
		real_tokens = self.data2list(channel,'REAL')
		imag_tokens = self.data2list(channel,'IMAG')
		dBm_tokens = self.data2list(channel,'MLOG')

		freqs_Hz = float(self.get_freq_cw())

		return {'trace_name': tracename ,
				'x': freqs_Hz, 
				'y_real': real_tokens, 
				'y_imag': imag_tokens, 
		  		'dBm_mag': dBm_tokens}    