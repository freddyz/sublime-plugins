import sublime
import sublime_plugin
import os
import json


class ToggleScopeHighlightCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		# Toggle the setting
		settings = self.view.settings()
		enabled = not settings.get('scope_highlight_enabled', False)
		settings.set('scope_highlight_enabled', enabled)
		
		# Apply or remove highlighting
		if enabled:
			sublime.status_message("Scope Highlight: ON")
			self.setup_color_scheme()
			self.apply_block_highlighting()
		else:
			sublime.status_message("Scope Highlight: OFF")
			self.remove_block_highlighting()
			self.restore_color_scheme()
	
	def setup_color_scheme(self):
		"""Create a custom color scheme that extends the current one"""
		settings = self.view.settings()
		original_scheme = settings.get('color_scheme')
		
		# Store original if not already stored
		if not settings.has('scope_highlight_original_scheme'):
			settings.set('scope_highlight_original_scheme', original_scheme)
		
		# Apply the custom scheme (it extends Mariana with our scope colors)
		settings.set('color_scheme', 'Packages/scope_highlight/ScopeHighlight.sublime-color-scheme')
	
	def restore_color_scheme(self):
		"""Restore the original color scheme"""
		settings = self.view.settings()
		original = settings.get('scope_highlight_original_scheme')
		if original:
			settings.set('color_scheme', original)
			settings.erase('scope_highlight_original_scheme')
	
	def find_blocks(self):
		"""Find all curly brace blocks and their nesting levels"""
		content = self.view.substr(sublime.Region(0, self.view.size()))
		blocks = []
		stack = []
		
		for i, char in enumerate(content):
			if char == '{':
				stack.append(i)
			elif char == '}' and stack:
				start = stack.pop()
				depth = len(stack)
				# Create region from start+1 to end (inside the braces)
				if i > start + 1:  # Only if there's content inside
					blocks.append((sublime.Region(start + 1, i), depth))
		
		return blocks
	
	def apply_block_highlighting(self):
		blocks = self.find_blocks()
		
		# Group blocks by depth
		depth_regions = {}
		for region, depth in blocks:
			if depth not in depth_regions:
				depth_regions[depth] = []
			depth_regions[depth].append(region)
		
		# Apply regions for each depth level
		for depth, regions in depth_regions.items():
			scope_index = min(depth, 4)  # Max 5 levels (0-4)
			region_key = 'scope_highlight_depth_{}'.format(depth)
			scope_name = 'scope.highlight.{}'.format(scope_index)
			
			self.view.add_regions(
				region_key,
				regions,
				scope_name,
				'',
				sublime.DRAW_NO_OUTLINE
			)
	
	def remove_block_highlighting(self):
		# Remove all depth regions
		for i in range(10):  # Remove up to 10 depth levels
			self.view.erase_regions('scope_highlight_depth_{}'.format(i))


class ScopeHighlightListener(sublime_plugin.ViewEventListener):
	def on_modified_async(self):
		# Auto-update highlighting if enabled
		if self.view.settings().get('scope_highlight_enabled', False):
			# Clear old regions
			for i in range(10):
				self.view.erase_regions('scope_highlight_depth_{}'.format(i))
			# Reapply
			command = ToggleScopeHighlightCommand(self.view)
			command.apply_block_highlighting()