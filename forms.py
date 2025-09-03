from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DateField, SelectField
from wtforms.validators import DataRequired, Length

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class LeaveApplicationForm(FlaskForm):
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    reason = TextAreaField('Reason', validators=[DataRequired(), Length(min=10)])
    submit = SubmitField('Apply')

class LeaveReviewForm(FlaskForm):
    status = SelectField('Status', choices=[('Approved', 'Approve'), ('Rejected', 'Reject')], validators=[DataRequired()])
    submit = SubmitField('Submit')